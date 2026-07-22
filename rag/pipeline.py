import time
import logging
import re
from groq import Groq
from config.config import Config
from embeddings.embedder import Embedder
from vector_store.store import VectorStore
from rag.memory import ChatMemory

logger = logging.getLogger("RAGPipeline")

class RAGPipeline:
    def __init__(self, vector_store: VectorStore = None):
        self.vector_store = vector_store if vector_store is not None else VectorStore()
        self.embedder = Embedder()
        
    def _compute_keyword_score(self, query: str, chunk_text: str) -> float:
        """
        Computes a simple term frequency (TF) keyword overlap score.
        Splits text, removes simple stop words, and counts frequencies of query tokens.
        """
        # Tokenize query & text
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were', 'to', 'in', 'of', 'for', 'on', 'with', 'at', 'by', 'from'}
        
        query_words = [w.lower() for w in re.findall(r'\w+', query) if w.lower() not in stop_words]
        chunk_words = [w.lower() for w in re.findall(r'\w+', chunk_text)]
        
        if not query_words or not chunk_words:
            return 0.0
            
        # Count occurrences of query words in chunk
        overlap_count = sum(1 for w in chunk_words if w in query_words)
        
        # Calculate term frequency
        score = overlap_count / len(chunk_words)
        return float(score)

    def retrieve(self, query: str, top_k: int = 5, hybrid_alpha: float = 0.7) -> list[dict]:
        """
        Retrieves matching chunks using Hybrid Search (Semantic Vector + TF Keyword).
        hybrid_alpha: Weight given to semantic search (0.0 = pure keyword, 1.0 = pure semantic).
        """
        # 1. Semantic Vector Search
        query_emb = self.embedder.embed_query(query)
        vector_results = self.vector_store.similarity_search(query_emb, top_k=top_k * 2)
        
        if not vector_results:
            return []
            
        # 2. Compute Hybrid Scores
        hybrid_results = []
        
        # Determine max vector and keyword scores for normalization
        max_vec = max(r["score"] for r in vector_results) if vector_results else 1.0
        min_vec = min(r["score"] for r in vector_results) if vector_results else 0.0
        vec_range = max_vec - min_vec if max_vec != min_vec else 1.0
        
        # Compute keyword scores
        keyword_scores = [self._compute_keyword_score(query, r["text"]) for r in vector_results]
        max_kw = max(keyword_scores) if keyword_scores else 1.0
        min_kw = min(keyword_scores) if keyword_scores else 0.0
        kw_range = max_kw - min_kw if max_kw != min_kw else 1.0
        
        for r, kw_score in zip(vector_results, keyword_scores):
            # Normalize scores to [0, 1]
            norm_vec = (r["score"] - min_vec) / vec_range
            norm_kw = (kw_score - min_kw) / kw_range if kw_range != 0 else 0.0
            
            # Linear combination
            combined_score = (hybrid_alpha * norm_vec) + ((1 - hybrid_alpha) * norm_kw)
            
            hybrid_results.append({
                "text": r["text"],
                "metadata": r["metadata"],
                "score": combined_score,
                "vector_score": r["score"],
                "keyword_score": kw_score
            })
            
        # 3. Rerank based on combined hybrid score and return top K
        hybrid_results.sort(key=lambda x: x["score"], reverse=True)
        return hybrid_results[:top_k]

    def query(self, 
              query: str, 
              api_key: str = None, 
              model_name: str = "llama-3.3-70b-versatile", 
              temperature: float = 0.2, 
              top_k: int = 5,
              hybrid_alpha: float = 0.7) -> tuple[str, list[dict], float]:
        """
        Executes RAG Pipeline: retrieve relevant chunks, format prompt, call LLM, and log.
        Returns: (answer_string, list_of_cited_chunks, latency_seconds)
        """
        start_time = time.time()
        
        # Resolve Groq API key
        groq_api_key = api_key if api_key else Config.GROQ_API_KEY
        if not groq_api_key:
            raise ValueError("Groq API Key is missing. Please set it in .env or Settings page.")
            
        # 1. Retrieval
        retrieved_chunks = self.retrieve(query, top_k=top_k, hybrid_alpha=hybrid_alpha)
        
        if not retrieved_chunks:
            no_context_ans = "I'm sorry, but no documents have been uploaded to search. Please upload documentation to begin querying."
            latency = time.time() - start_time
            return no_context_ans, [], latency
            
        # 2. Build Context
        context_blocks = []
        for idx, chunk in enumerate(retrieved_chunks):
            source_name = chunk["metadata"].get("source", "Unknown Document")
            chunk_idx = chunk["metadata"].get("chunk_idx", "N/A")
            # Extra properties if PDF or Word
            extra = ""
            if "page" in chunk["metadata"]:
                extra = f", Page: {chunk['metadata']['page']}"
            elif "paragraph" in chunk["metadata"]:
                extra = f", Paragraph: {chunk['metadata']['paragraph']}"
                
            block = f"--- DOCUMENT CHUNK {idx+1} [Source: {source_name}{extra}, Chunk ID: {chunk_idx}] ---\n{chunk['text']}"
            context_blocks.append(block)
            
        context_str = "\n\n".join(context_blocks)
        
        # 3. Retrieve Conversation History
        chat_history_str = ChatMemory.format_history_for_prompt(limit=4)
        
        # 4. Formulate System and User Prompts
        system_prompt = (
            "You are an expert Enterprise Technical Documentation RAG Assistant.\n"
            "Your task is to answer user queries with absolute accuracy, relying ONLY on the provided Technical Document Chunks.\n"
            "Strict Guidelines:\n"
            "1. Ground your answers strictly in the provided text chunks. Do not assume or extrapolate details.\n"
            "2. If the answer cannot be found in the document chunks, state: 'Based on the uploaded technical documentation, I cannot find the answer to this question.' Do not make up answers.\n"
            "3. You MUST cite your sources in the format: [Source: filename.ext, Page/Paragraph: X]. Do not cite if the information isn't in that chunk.\n"
            "4. Keep answers professional, concise, structured, and easy to read using markdown tables, bullet points, and code blocks where applicable."
        )
        
        user_prompt = (
            f"Technical Document Chunks:\n"
            f"{context_str}\n\n"
            f"Conversation History:\n"
            f"{chat_history_str}\n\n"
            f"User Question: {query}\n\n"
            f"Answer:"
        )
        
        # 5. Call LLM (Groq)
        try:
            client = Groq(api_key=groq_api_key)
            logger.info(f"Submitting request to Groq model: {model_name}...")
            
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=2048
            )
            
            answer = response.choices[0].message.content.strip()
            latency = time.time() - start_time
            
            # Save history
            ChatMemory.add_message("user", query)
            ChatMemory.add_message("assistant", answer)
            
            logger.info(f"RAG query completed in {latency:.2f}s.")
            return answer, retrieved_chunks, latency
            
        except Exception as e:
            logger.error(f"Error calling Groq API: {str(e)}")
            raise e
