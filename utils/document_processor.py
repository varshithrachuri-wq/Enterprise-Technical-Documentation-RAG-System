import os
import re
import logging
from pypdf import PdfReader
from docx import Document

logger = logging.getLogger("DocumentProcessor")

class DocumentProcessor:
    @staticmethod
    def extract_text(file_path: str) -> tuple[str, list[dict]]:
        """
        Extracts plain text and page/paragraph-level metadata from a document.
        Supported formats: .pdf, .docx, .txt, .md
        Returns: (full_text, metadata_list)
        """
        _, ext = os.path.splitext(file_path.lower())
        full_text = ""
        metadata_list = []
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        
        try:
            if ext == '.pdf':
                reader = PdfReader(file_path)
                logger.info(f"Extracting PDF text from {file_name} ({len(reader.pages)} pages)")
                
                for page_idx, page in enumerate(reader.pages):
                    text = page.extract_text()
                    if text:
                        # Clean simple control chars
                        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', text)
                        page_text = text.strip()
                        if page_text:
                            full_text += page_text + "\n\n"
                            metadata_list.append({
                                "source": file_name,
                                "type": "pdf",
                                "page": page_idx + 1,
                                "size_bytes": file_size
                            })
                            
            elif ext == '.docx':
                doc = Document(file_path)
                logger.info(f"Extracting Word DOCX text from {file_name}")
                
                paragraph_texts = []
                for p_idx, para in enumerate(doc.paragraphs):
                    p_text = para.text.strip()
                    if p_text:
                        # Clean control chars
                        p_text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', p_text)
                        paragraph_texts.append(p_text)
                        metadata_list.append({
                            "source": file_name,
                            "type": "docx",
                            "paragraph": p_idx + 1,
                            "size_bytes": file_size
                        })
                full_text = "\n\n".join(paragraph_texts)
                
            elif ext in ('.txt', '.md'):
                logger.info(f"Extracting plain text/markdown from {file_name}")
                # Try UTF-8 first, fallback to ISO-8859-1
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        full_text = f.read()
                except UnicodeDecodeError:
                    with open(file_path, 'r', encoding='iso-8859-1') as f:
                        full_text = f.read()
                
                # Basic cleaning
                full_text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', full_text).strip()
                metadata_list.append({
                    "source": file_name,
                    "type": ext[1:],
                    "size_bytes": file_size
                })
                
            else:
                raise ValueError(f"Unsupported file format: {ext}")
                
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            raise e
            
        return full_text, metadata_list

    @staticmethod
    def clean_text(text: str) -> str:
        """Standardizes whitespaces and cleans unneeded character sequences."""
        # Replace multiple spaces with a single space
        text = re.sub(r'[ \t]+', ' ', text)
        # Replace multiple newlines with at most double newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    @classmethod
    def split_text_recursively(cls, text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> list[str]:
        """
        Splits text recursively using structural boundaries to preserve context.
        Attempts to split on paragraphs (\n\n), sentences (\n or . ), words (space), then chars.
        """
        text = cls.clean_text(text)
        separators = ["\n\n", "\n", ". ", "? ", "! ", " ", ""]
        
        def split_helper(txt: str, seps: list[str]) -> list[str]:
            if len(txt) <= chunk_size:
                return [txt]
            if not seps:
                # If no separators left, split by character chunks
                return [txt[i:i+chunk_size] for i in range(0, len(txt), chunk_size)]
                
            current_sep = seps[0]
            next_seps = seps[1:]
            
            # Split text by current separator
            if current_sep == "":
                splits = list(txt)
            else:
                # Keep separator where possible for context
                splits = txt.split(current_sep)
                
            chunks = []
            current_chunk = ""
            
            for part in splits:
                if current_sep != "" and part != splits[0]:
                    part_with_sep = current_sep + part
                else:
                    part_with_sep = part
                
                # If the part itself exceeds chunk size, split it with next separator
                if len(part_with_sep) > chunk_size:
                    if current_chunk:
                        chunks.append(current_chunk)
                        current_chunk = ""
                    sub_splits = split_helper(part_with_sep, next_seps)
                    chunks.extend(sub_splits)
                elif len(current_chunk) + len(part_with_sep) <= chunk_size:
                    current_chunk += part_with_sep
                else:
                    chunks.append(current_chunk)
                    current_chunk = part_with_sep
            
            if current_chunk:
                chunks.append(current_chunk)
                
            return chunks

        raw_chunks = split_helper(text, separators)
        
        # Apply chunk overlapping
        overlapped_chunks = []
        for i, chunk in enumerate(raw_chunks):
            if i == 0:
                overlapped_chunks.append(chunk)
            else:
                # Add overlap from the end of the previous chunk
                overlap_text = raw_chunks[i-1][-chunk_overlap:] if len(raw_chunks[i-1]) >= chunk_overlap else raw_chunks[i-1]
                overlapped_chunks.append((overlap_text + chunk)[:chunk_size])
                
        return [c.strip() for c in overlapped_chunks if c.strip()]

    @classmethod
    def process_document(cls, file_path: str, chunk_size: int = 800, chunk_overlap: int = 150) -> list[dict]:
        """
        Parses a document, splits it, and returns list of chunk dictionaries with metadata.
        Each chunk is represented as:
        {
            "text": str,
            "metadata": {
                "source": str,
                "type": str,
                "chunk_idx": int,
                "size_bytes": int,
                ...other details
            }
        }
        """
        full_text, raw_metadata = cls.extract_text(file_path)
        chunks = cls.split_text_recursively(full_text, chunk_size, chunk_overlap)
        
        processed_chunks = []
        base_metadata = raw_metadata[0] if raw_metadata else {"source": os.path.basename(file_path), "type": "unknown", "size_bytes": os.path.getsize(file_path)}
        
        for idx, chunk_text in enumerate(chunks):
            chunk_metadata = base_metadata.copy()
            chunk_metadata["chunk_idx"] = idx + 1
            
            # If PDF, attempt to determine the page number of this chunk based on text location
            # Simple heuristic: find which page this text belongs to
            if base_metadata.get("type") == "pdf" and len(raw_metadata) > 1:
                # We can match chunks back to pages roughly
                matched_page = 1
                for page_meta in raw_metadata:
                    # If page contains a portion of this text
                    page_num = page_meta.get("page", 1)
                    # Use a small substring check
                    search_snippet = chunk_text[:50]
                    # We can store the page mapping or default to page_num
                    # For simplicity, we assign based on index ratio if exact match is hard
                    # Let's check a robust page ratio mapping or leave it as the average
                    pass
            
            processed_chunks.append({
                "text": chunk_text,
                "metadata": chunk_metadata
            })
            
        logger.info(f"Processed {len(processed_chunks)} chunks for {base_metadata['source']}")
        return processed_chunks
