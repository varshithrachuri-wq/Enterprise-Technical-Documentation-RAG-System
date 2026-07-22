import os
import time
import shutil
import logging
import pandas as pd
import streamlit as st
import boto3

# Configuration
from config.config import Config

# Initialize configuration directories
Config.initialize_directories()

# Setup Streamlit page configuration FIRST (must be first streamlit command)
st.set_page_config(
    page_title="Enterprise Technical RAG",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Core imports
from authentication.auth import login_user, signup_user
from utils.document_processor import DocumentProcessor
from utils.analytics import (
    log_query, log_feedback, log_upload, delete_upload_log,
    get_uploaded_files_list, get_analytics_summary
)
from utils.exporter import ChatExporter
from embeddings.embedder import Embedder
from vector_store.store import VectorStore
from rag.pipeline import RAGPipeline
from rag.memory import ChatMemory
from components.ui import UI

logger = logging.getLogger("RAGApp")

# Initialize session state variables
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""
if "user_id" not in st.session_state:
    st.session_state["user_id"] = None
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True
if "groq_key" not in st.session_state:
    st.session_state["groq_key"] = Config.GROQ_API_KEY
if "rag_model" not in st.session_state:
    st.session_state["rag_model"] = "llama-3.3-70b-versatile"
if "temperature" not in st.session_state:
    st.session_state["temperature"] = 0.2
if "top_k" not in st.session_state:
    st.session_state["top_k"] = 5
if "hybrid_alpha" not in st.session_state:
    st.session_state["hybrid_alpha"] = 0.7
if "active_tab" not in st.session_state:
    st.session_state["active_tab"] = "📊 Dashboard"

# Initialize Singletons in Streamlit session state to cache across scripts
if "vector_store" not in st.session_state:
    st.session_state["vector_store"] = VectorStore()
if "rag_pipeline" not in st.session_state:
    st.session_state["rag_pipeline"] = RAGPipeline(vector_store=st.session_state["vector_store"])

# Inject Custom CSS
UI.inject_custom_css(st.session_state["dark_mode"])

# Ensure uploads directory is created locally
os.makedirs(Config.UPLOAD_DIR, exist_ok=True)

# Helper function to upload to S3 if configured
def sync_to_s3(local_file_path, filename):
    if Config.USE_S3_STORAGE and Config.AWS_S3_BUCKET_NAME:
        try:
            s3_client = boto3.client(
                's3',
                aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
                region_name=Config.AWS_DEFAULT_REGION
            )
            s3_client.upload_file(local_file_path, Config.AWS_S3_BUCKET_NAME, filename)
            return True
        except Exception as e:
            logger.error(f"S3 sync failed for {filename}: {str(e)}")
            st.warning(f"AWS S3 Cloud sync warning: {str(e)}")
    return False

# Helper function to delete from S3 if configured
def delete_from_s3(filename):
    if Config.USE_S3_STORAGE and Config.AWS_S3_BUCKET_NAME:
        try:
            s3_client = boto3.client(
                's3',
                aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
                region_name=Config.AWS_DEFAULT_REGION
            )
            s3_client.delete_object(Bucket=Config.AWS_S3_BUCKET_NAME, Key=filename)
            return True
        except Exception as e:
            logger.error(f"S3 deletion failed for {filename}: {str(e)}")
    return False

# ==========================================
# AUTHENTICATION SCREEN
# ==========================================
if not st.session_state["authenticated"]:
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        title_color = "#00F2FE" if st.session_state["dark_mode"] else "#0F766E"
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        st.markdown(f"<h1 style='text-align: center; color: {title_color};'>Enterprise Technical RAG</h1>", unsafe_allow_html=True)
        st.markdown("<h4 style='text-align: center; color: #94A3B8; margin-bottom: 30px;'>Technical Documentation RAG System</h4>", unsafe_allow_html=True)
        
        tab_login, tab_signup = st.tabs(["🔑 Login", "👤 Sign Up"])
        
        with tab_login:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            login_user_input = st.text_input("Username", key="login_username")
            login_pass_input = st.text_input("Password", type="password", key="login_password")
            
            if st.button("Sign In", use_container_width=True):
                user, message = login_user(login_user_input, login_pass_input)
                if user:
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = user["username"]
                    st.session_state["user_id"] = user["id"]
                    st.success(message)
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(message)
            st.markdown('</div>', unsafe_allow_html=True)
            
        with tab_signup:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            signup_user_input = st.text_input("Username", key="signup_username")
            signup_email_input = st.text_input("Email Address", key="signup_email")
            signup_pass_input = st.text_input("Password", type="password", key="signup_password")
            signup_pass_confirm = st.text_input("Confirm Password", type="password", key="signup_pass_confirm")
            
            if st.button("Create Account", use_container_width=True):
                if signup_pass_input != signup_pass_confirm:
                    st.error("Passwords do not match.")
                elif len(signup_pass_input) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    success, message = signup_user(signup_user_input, signup_email_input, signup_pass_input)
                    if success:
                        st.success("Account created successfully! Please log in.")
                    else:
                        st.error(message)
            st.markdown('</div>', unsafe_allow_html=True)
            
    st.stop()

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================
with st.sidebar:
    title_color = "#00F2FE" if st.session_state["dark_mode"] else "#0F766E"
    st.markdown(f"<h2 style='color: {title_color};'>Enterprise RAG</h2>", unsafe_allow_html=True)
    st.markdown(f"Welcome, **{st.session_state['username']}**! 👋")
    
    # Active S3 Status Badge
    is_s3_enabled = Config.USE_S3_STORAGE and Config.AWS_S3_BUCKET_NAME != ""
    st.markdown("<div style='margin-bottom: 10px;'>Storage Backend:</div>", unsafe_allow_html=True)
    if is_s3_enabled:
        UI.render_status_badge(True, f"AWS S3: {Config.AWS_S3_BUCKET_NAME}")
    else:
        UI.render_status_badge(False, "Local File System")
        
    st.markdown("---")
    
    # Custom Sidebar Navigation Menu
    nav_options = [
        "📊 Dashboard",
        "📁 Document Manager",
        "💬 AI Chat",
        "📈 Analytics",
        "⚙️ Settings"
    ]
    
    # Render Navigation
    for opt in nav_options:
        if st.button(opt, use_container_width=True, type="primary" if st.session_state["active_tab"] == opt else "secondary"):
            st.session_state["active_tab"] = opt
            st.rerun()
            
    st.markdown("---")
    if st.button("🔓 Sign Out", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state["username"] = ""
        st.session_state["user_id"] = None
        ChatMemory.clear()
        st.rerun()

# ==========================================
# MAIN APP BODY
# ==========================================

# Resolve dynamic title
st.markdown(f"<h1 class='glow-header'>{st.session_state['active_tab'][2:]}</h1>", unsafe_allow_html=True)

# ------------------------------------------
# TAB 1: DASHBOARD
# ------------------------------------------
if st.session_state["active_tab"] == "📊 Dashboard":
    # Load metrics summaries
    db_stats = st.session_state["vector_store"].get_stats()
    sys_summary = get_analytics_summary()
    
    # Render KPI Cards in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        UI.render_metric_card("Indexed Documents", db_stats["total_files"], desc="Total uploaded files in database", icon="📁")
    with col2:
        UI.render_metric_card("Vector Chunks", db_stats["total_chunks"], desc="Total segments embedded in index", icon="🧩")
    with col3:
        UI.render_metric_card("Queries Answered", sys_summary["total_queries"], desc="Total processed user requests", icon="💬")
    with col4:
        # Format storage size nicely
        bytes_size = sys_summary["total_storage_bytes"]
        if bytes_size >= 1024 * 1024:
            formatted_size = f"{bytes_size / (1024 * 1024):.2f} MB"
        else:
            formatted_size = f"{bytes_size / 1024:.2f} KB"
        UI.render_metric_card("Storage Usage", formatted_size, desc="Combined size of files stored", icon="💾")
        
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    
    # Secondary stats & System logs
    col_left, col_right = st.columns([2, 1])
    
    with col_left:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("System Status")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            st.write("**Vector Engine Backend:**", db_stats["backend"])
            st.write("**Local Vector Index Location:**", f"`{Config.VECTOR_DB_DIR}`")
            st.write("**Database File:**", f"`{os.path.basename(Config.SQLITE_DB_PATH)}`")
        with col_s2:
            st.write("**Embedding Dimension:**", st.session_state["vector_store"].dimension)
            st.write("**Average Retrieval Latency:**", f"{sys_summary['avg_latency']:.3f} seconds")
            st.write("**API Key Configured:**", "Yes ✅" if st.session_state["groq_key"] else "No ❌ (Set in Settings)")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Display Quick Guide
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Quick Start Guide")
        st.write("""
        1. **Configure Model**: Go to **⚙️ Settings** to enter your Groq API Key and adjust retrieval values.
        2. **Upload Documents**: Visit **📁 Document Manager** to upload PDF, Word, Markdown, or text documents.
        3. **Start Chatting**: Jump to **💬 AI Chat** to run queries against your documents with precise source citations.
        4. **Track Performance**: Review usage metrics, response speeds, and user feedback logs on **📈 Analytics**.
        """)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("User Feedback Summary")
        
        thumbs_up = sys_summary["thumbs_up"]
        thumbs_down = sys_summary["thumbs_down"]
        total_feedback = thumbs_up + thumbs_down
        
        if total_feedback > 0:
            satisfied_pct = (thumbs_up / total_feedback) * 100
            st.metric("Helpful Queries", f"{satisfied_pct:.1f}%", f"+{thumbs_up} helpful")
            
            # Simple bar chart representation
            feedback_df = pd.DataFrame({
                "Feedback": ["Thumbs Up (Helpful)", "Thumbs Down (Unhelpful)"],
                "Count": [thumbs_up, thumbs_down]
            })
            st.bar_chart(feedback_df.set_index("Feedback"))
        else:
            st.info("No feedback metrics logged yet. Rate query outputs in the chat page to collect data.")
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# TAB 2: DOCUMENT MANAGER
# ------------------------------------------
elif st.session_state["active_tab"] == "📁 Document Manager":
    st.write("Upload, inspect, and delete manuals or SOP documents. Files are split into chunks and indexed automatically.")
    
    col_up, col_list = st.columns([1, 1])
    
    with col_up:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Upload New Documents")
        uploaded_files = st.file_uploader(
            "Drag & drop documents here",
            type=["pdf", "docx", "txt", "md"],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            # Process uploads button
            if st.button("⚡ Index Uploaded Documents", use_container_width=True):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                embedder_inst = Embedder()
                
                for idx, uploaded_file in enumerate(uploaded_files):
                    status_text.text(f"Processing '{uploaded_file.name}'...")
                    
                    # 1. Save locally
                    local_path = os.path.join(Config.UPLOAD_DIR, uploaded_file.name)
                    with open(local_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                        
                    file_size = len(uploaded_file.getbuffer())
                    
                    # Sync to S3 if enabled
                    sync_to_s3(local_path, uploaded_file.name)
                    
                    # 2. Parse and chunk
                    try:
                        chunks = DocumentProcessor.process_document(local_path)
                        
                        if chunks:
                            # 3. Generate embeddings
                            texts = [c["text"] for c in chunks]
                            status_text.text(f"Generating vector embeddings for {len(chunks)} chunks...")
                            embs = embedder_inst.embed_documents(texts)
                            
                            # 4. Add to vector store
                            st.session_state["vector_store"].add_chunks(chunks, embs)
                            
                            # 5. Log in DB
                            log_upload(st.session_state["user_id"], st.session_state["username"], uploaded_file.name, file_size)
                        else:
                            st.warning(f"File '{uploaded_file.name}' was successfully uploaded but contained no readable text.")
                    except Exception as e:
                        st.error(f"Error indexing '{uploaded_file.name}': {str(e)}")
                        # clean up local file if failed
                        if os.path.exists(local_path):
                            os.remove(local_path)
                            
                    # Update progress
                    progress_val = int((idx + 1) / len(uploaded_files) * 100)
                    progress_bar.progress(progress_val)
                    
                status_text.text("All documents processed and indexed successfully!")
                st.balloons()
                time.sleep(1.0)
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col_list:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Indexed Documents")
        
        tracked_files = get_uploaded_files_list()
        
        if not tracked_files:
            st.info("No documents are currently indexed.")
        else:
            for idx, file in enumerate(tracked_files):
                file_name = file["filename"]
                size_mb = file["file_size"] / (1024 * 1024)
                size_str = f"{size_mb:.2f} MB" if size_mb >= 0.1 else f"{file['file_size'] / 1024:.1f} KB"
                uploaded_date = file["timestamp"]
                uploaded_by = file["username"]
                
                col_det, col_btn = st.columns([4, 1])
                with col_det:
                    st.markdown(f"**{file_name}**")
                    st.caption(f"Size: {size_str} | Date: {uploaded_date} | User: {uploaded_by}")
                with col_btn:
                    # Render delete button
                    if st.button("🗑️ Delete", key=f"del-{idx}", help="Wipes from database and vector index"):
                        with st.spinner("Deleting..."):
                            # Delete local file
                            local_file_path = os.path.join(Config.UPLOAD_DIR, file_name)
                            if os.path.exists(local_file_path):
                                os.remove(local_file_path)
                                
                            # Delete S3 if active
                            delete_from_s3(file_name)
                            
                            # Remove from vector store
                            st.session_state["vector_store"].delete_file_chunks(file_name)
                            
                            # Remove from upload logs
                            delete_upload_log(file_name)
                            
                            st.toast(f"Successfully deleted '{file_name}' from the system.")
                            time.sleep(0.5)
                            st.rerun()
                st.markdown("<hr style='margin: 8px 0; opacity: 0.3;'>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# TAB 3: AI CHAT
# ------------------------------------------
elif st.session_state["active_tab"] == "💬 AI Chat":
    # Check if Groq key exists
    if not st.session_state["groq_key"]:
        st.warning("⚠️ Groq API Key is not configured. Please go to the ⚙️ Settings page to set your API Key.")
        st.stop()
        
    db_stats = st.session_state["vector_store"].get_stats()
    if db_stats["total_chunks"] == 0:
        st.info("💡 No documents have been indexed yet. Go to **📁 Document Manager** to upload documents before querying.")
        st.stop()
        
    # Render layout columns
    col_chat, col_cite = st.columns([2, 1])
    
    with col_chat:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("RAG Conversation Panel")
        
        # Initialize memory
        ChatMemory.initialize_session_state()
        
        # Display existing message history
        for idx, msg in enumerate(st.session_state["chat_history"]):
            role = msg["role"]
            content = msg["content"]
            
            with st.chat_message(role):
                st.write(content)
                if role == "assistant":
                    # Copy clipboard and feedback
                    subcol1, subcol2 = st.columns([1, 4])
                    with subcol1:
                        # Simple Copy Button
                        UI.copy_to_clipboard_button(content, key_suffix=f"chat-{idx}")
                        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Chat input bar
        user_input = st.chat_input("Ask a question about your manuals...")
        
        if user_input:
            # Display user message
            with st.chat_message("user"):
                st.write(user_input)
                
            # Response container
            with st.chat_message("assistant"):
                # Render loading typing animation
                placeholder = st.empty()
                with placeholder.container():
                    UI.display_typing_animation()
                    
                # Run RAG Query
                try:
                    ans, citations, latency = st.session_state["rag_pipeline"].query(
                        query=user_input,
                        api_key=st.session_state["groq_key"],
                        model_name=st.session_state["rag_model"],
                        temperature=st.session_state["temperature"],
                        top_k=st.session_state["top_k"],
                        hybrid_alpha=st.session_state["hybrid_alpha"]
                    )
                    
                    # Store citations in session state to display on the side panel
                    st.session_state["last_citations"] = citations
                    st.session_state["last_latency"] = latency
                    
                    # Log query in database
                    q_id = log_query(
                        user_id=st.session_state["user_id"],
                        username=st.session_state["username"],
                        query=user_input,
                        response=ans,
                        latency=latency
                    )
                    st.session_state["last_query_id"] = q_id
                    
                    # Clear typing animation and write answer
                    placeholder.empty()
                    st.write(ans)
                    
                    # Render utilities
                    subcol1, subcol2 = st.columns([1, 4])
                    with subcol1:
                        UI.copy_to_clipboard_button(ans, key_suffix="chat-last")
                        
                    # Rerun to draw citations on side panel and refresh chat history UI
                    st.rerun()
                    
                except Exception as e:
                    placeholder.empty()
                    st.error(f"Failed to generate AI response: {str(e)}")
                    
    with col_cite:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Citations & Performance")
        
        # Export Actions
        if st.session_state["chat_history"]:
            # Download PDF button
            try:
                pdf_buffer = ChatExporter.export_chat_to_pdf(st.session_state["chat_history"], st.session_state["username"])
                st.download_button(
                    label="📥 Export Chat History (PDF)",
                    data=pdf_buffer,
                    file_name=f"chat_transcript_{st.session_state['username']}_{int(time.time())}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as ex:
                st.error(f"Error compiling PDF: {str(ex)}")
                
            # Clear chat
            if st.button("🧹 Clear Chat History", use_container_width=True):
                ChatMemory.clear()
                if "last_citations" in st.session_state:
                    del st.session_state["last_citations"]
                st.toast("Chat history cleared.")
                time.sleep(0.5)
                st.rerun()
                
            st.markdown("<hr style='margin: 12px 0; opacity: 0.3;'>", unsafe_allow_html=True)
            
        # Display Citation List
        if "last_citations" in st.session_state and st.session_state["last_citations"]:
            st.metric("Response Latency", f"{st.session_state['last_latency']:.2f}s")
            
            # Feedback Panel
            st.markdown("**Was this response helpful?**")
            feed_col1, feed_col2 = st.columns(2)
            with feed_col1:
                if st.button("👍 Helpful", use_container_width=True):
                    if "last_query_id" in st.session_state:
                        log_feedback(st.session_state["last_query_id"], 1)
                        st.toast("Thank you for your feedback!")
            with feed_col2:
                if st.button("👎 Unhelpful", use_container_width=True):
                    if "last_query_id" in st.session_state:
                        log_feedback(st.session_state["last_query_id"], -1)
                        st.toast("Feedback recorded.")
                        
            st.markdown("<hr style='margin: 12px 0; opacity: 0.3;'>", unsafe_allow_html=True)
            st.markdown("**Retrieved Documentation Chunks:**")
            
            for idx, chunk in enumerate(st.session_state["last_citations"]):
                meta = chunk["metadata"]
                filename = meta.get("source", "Unknown Document")
                score = chunk.get("score", 0.0)
                chunk_id = meta.get("chunk_idx", "N/A")
                
                # Dynamic page or paragraph label
                location = ""
                if "page" in meta:
                    location = f", Page {meta['page']}"
                elif "paragraph" in meta:
                    location = f", Paragraph {meta['paragraph']}"
                    
                with st.expander(f"[{idx+1}] {filename}{location} (Score: {score:.2f})"):
                    st.markdown(f"**Chunk ID:** `{chunk_id}`")
                    st.write(chunk["text"])
        else:
            st.info("Submit a question to see source citations and processing performance indicators here.")
            
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# TAB 4: ANALYTICS
# ------------------------------------------
elif st.session_state["active_tab"] == "📈 Analytics":
    summary = get_analytics_summary()
    
    if summary["total_queries"] == 0:
        st.info("No queries have been answered yet. Send messages in chat to collect metrics.")
    else:
        # Load logs from database
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        df_queries = pd.read_sql_query("SELECT id, username, latency, timestamp FROM queries ORDER BY id DESC", conn)
        df_feedback = pd.read_sql_query("SELECT query_id, rating, comments, timestamp FROM feedback", conn)
        conn.close()
        
        # 1. Performance Overview Charts
        col_c1, col_c2 = st.columns(2)
        
        with col_c1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Query Latencies (Seconds)")
            # Line chart of query times
            chart_df = df_queries.copy()
            chart_df['Query Number'] = chart_df.index[::-1]
            st.line_chart(chart_df.set_index("Query Number")["latency"])
            st.markdown('</div>', unsafe_allow_html=True)
            
        with col_c2:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Query Distribution by User")
            user_counts = df_queries["username"].value_counts().reset_index()
            user_counts.columns = ["User", "Queries"]
            st.bar_chart(user_counts.set_index("User"))
            st.markdown('</div>', unsafe_allow_html=True)
            
        # 2. Audit Trails & Logs Tables
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Recent System Query Logs")
        
        # Clean columns for display
        display_df = df_queries.merge(df_feedback, left_on="id", right_on="query_id", how="left")
        display_df = display_df[["timestamp_x", "username", "latency", "rating", "comments"]]
        display_df.columns = ["Timestamp", "User", "Latency (s)", "Feedback Score", "Comment"]
        # fill empty values
        display_df["Feedback Score"] = display_df["Feedback Score"].apply(lambda x: "👍 Helpful" if x == 1 else ("👎 Unhelpful" if x == -1 else "No Rating"))
        display_df["Comment"] = display_df["Comment"].fillna("—")
        
        st.dataframe(display_df, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# TAB 5: SETTINGS
# ------------------------------------------
elif st.session_state["active_tab"] == "⚙️ Settings":
    col_sett, col_db = st.columns([2, 1])
    
    with col_sett:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Model Configuration Override")
        
        # Groq API key configuration
        key_input = st.text_input("Groq Cloud API Key", value=st.session_state["groq_key"], type="password")
        if key_input != st.session_state["groq_key"]:
            st.session_state["groq_key"] = key_input
            st.success("API key cached in session state!")
            
        # LLM Model dropdown
        model_opts = [
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "llama-3.1-70b-versatile"
        ]
        sel_model = st.selectbox("Active Inference Model", options=model_opts, index=model_opts.index(st.session_state["rag_model"]))
        if sel_model != st.session_state["rag_model"]:
            st.session_state["rag_model"] = sel_model
            st.success(f"Model updated to {sel_model}!")
            
        # Generation values
        temp_input = st.slider("LLM Temperature (Creativity)", min_value=0.0, max_value=1.0, value=st.session_state["temperature"], step=0.05)
        st.session_state["temperature"] = temp_input
        
        # Retrieval values
        tk_input = st.slider("Top-K Document Chunks to Retrieve", min_value=1, max_value=10, value=st.session_state["top_k"], step=1)
        st.session_state["top_k"] = tk_input
        
        # Hybrid alpha
        alpha_input = st.slider("Hybrid Search Weight (Alpha)", min_value=0.0, max_value=1.0, value=st.session_state["hybrid_alpha"], step=0.05, 
                                help="Weight given to semantic vector search. 1.0 = Pure Vector, 0.0 = Pure Term-Overlap Keyword")
        st.session_state["hybrid_alpha"] = alpha_input
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Display settings
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Display & Themes")
        dm_input = st.toggle("Dark Mode Premium Styling", value=st.session_state["dark_mode"])
        if dm_input != st.session_state["dark_mode"]:
            st.session_state["dark_mode"] = dm_input
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col_db:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Database Utilities")
        
        # Wipe indices & chat
        if st.button("🧼 Reset Chat History", use_container_width=True):
            ChatMemory.clear()
            st.success("Conversation history cleared from session.")
            
        st.markdown("---")
        st.write("**⚠️ Danger Zone**")
        st.caption("Rebuilding vectors wipes current FAISS/NumPy collections and indexes. It will scan and re-embed all uploaded manuals stored on the server disk.")
        
        if st.button("🔥 Rebuild Vector Database", use_container_width=True, type="secondary"):
            tracked_files = get_uploaded_files_list()
            
            if not tracked_files:
                st.warning("No documents are uploaded to rebuild from. Clearing indices.")
                st.session_state["vector_store"].clear()
                st.success("Vector DB index reset.")
            else:
                with st.spinner("Wiping and rebuilding indexes from scratch..."):
                    # Wipe
                    st.session_state["vector_store"].clear()
                    
                    # Rebuild
                    embedder_inst = Embedder()
                    rebuilt_count = 0
                    
                    for file in tracked_files:
                        file_name = file["filename"]
                        local_path = os.path.join(Config.UPLOAD_DIR, file_name)
                        
                        if os.path.exists(local_path):
                            try:
                                chunks = DocumentProcessor.process_document(local_path)
                                if chunks:
                                    texts = [c["text"] for c in chunks]
                                    embs = embedder_inst.embed_documents(texts)
                                    st.session_state["vector_store"].add_chunks(chunks, embs)
                                    rebuilt_count += 1
                            except Exception as ex:
                                logger.error(f"Failed to rebuild file '{file_name}': {str(ex)}")
                                
                    st.success(f"Successfully rebuilt vector index for {rebuilt_count} documents!")
                    time.sleep(1.0)
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
