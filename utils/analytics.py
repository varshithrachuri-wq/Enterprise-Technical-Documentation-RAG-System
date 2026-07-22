import sqlite3
import logging
from datetime import datetime
from config.config import Config

logger = logging.getLogger("Analytics")

def get_db_connection():
    """Establishes connection to the SQLite database."""
    conn = sqlite3.connect(Config.SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_analytics_db():
    """Initializes tables for logging RAG queries, feedback, and user uploads."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Create queries log table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                query_text TEXT NOT NULL,
                response_text TEXT NOT NULL,
                latency REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create user feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                rating INTEGER NOT NULL, -- 1 for thumbs up, -1 for thumbs down
                comments TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (query_id) REFERENCES queries(id)
            )
        """)
        
        # Create document upload tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                filename TEXT UNIQUE NOT NULL,
                file_size INTEGER NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        logger.info("Analytics tables verified/initialized.")
    except Exception as e:
        logger.error(f"Error initializing analytics database: {str(e)}")
    finally:
        conn.close()

# Initialize analytics DB on import
init_analytics_db()

def log_query(user_id: int, username: str, query: str, response: str, latency: float) -> int:
    """Logs a search/generation query and returns its query log ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    query_id = -1
    try:
        cursor.execute(
            "INSERT INTO queries (user_id, username, query_text, response_text, latency) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, query, response, latency)
        )
        conn.commit()
        query_id = cursor.lastrowid
        logger.info(f"Query logged. ID: {query_id}. Latency: {latency:.2f}s")
    except Exception as e:
        logger.error(f"Failed to log query: {str(e)}")
    finally:
        conn.close()
    return query_id

def log_feedback(query_id: int, rating: int, comments: str = None) -> bool:
    """Logs user feedback (thumbs up/down) for a query."""
    if rating not in (1, -1):
        logger.error(f"Invalid rating value: {rating}")
        return False
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check if feedback already exists for this query_id, update if so
        cursor.execute("SELECT id FROM feedback WHERE query_id = ?", (query_id,))
        exists = cursor.fetchone()
        
        if exists:
            cursor.execute(
                "UPDATE feedback SET rating = ?, comments = ? WHERE query_id = ?",
                (rating, comments, query_id)
            )
        else:
            cursor.execute(
                "INSERT INTO feedback (query_id, rating, comments) VALUES (?, ?, ?)",
                (query_id, rating, comments)
            )
        conn.commit()
        logger.info(f"Feedback logged for Query ID: {query_id}. Rating: {rating}")
        return True
    except Exception as e:
        logger.error(f"Failed to log feedback: {str(e)}")
        return False
    finally:
        conn.close()

def log_upload(user_id: int, username: str, filename: str, file_size: int) -> bool:
    """Logs a document upload, preventing duplicates by updating the entry if it exists."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM uploads WHERE filename = ?", (filename,))
        exists = cursor.fetchone()
        
        if exists:
            cursor.execute(
                "UPDATE uploads SET user_id = ?, username = ?, file_size = ?, timestamp = CURRENT_TIMESTAMP WHERE filename = ?",
                (user_id, username, file_size, filename)
            )
        else:
            cursor.execute(
                "INSERT INTO uploads (user_id, username, filename, file_size) VALUES (?, ?, ?, ?)",
                (user_id, username, filename, file_size)
            )
        conn.commit()
        logger.info(f"Upload logged: '{filename}' ({file_size} bytes)")
        return True
    except Exception as e:
        logger.error(f"Failed to log upload: {str(e)}")
        return False
    finally:
        conn.close()

def delete_upload_log(filename: str) -> bool:
    """Removes a document's log entry from the upload logs."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM uploads WHERE filename = ?", (filename,))
        conn.commit()
        logger.info(f"Upload log deleted for '{filename}'")
        return True
    except Exception as e:
        logger.error(f"Failed to delete upload log: {str(e)}")
        return False
    finally:
        conn.close()

def get_uploaded_files_list() -> list[dict]:
    """Retrieves all tracked uploaded files and their sizes/upload dates."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT filename, file_size, timestamp, username FROM uploads ORDER BY timestamp DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Failed to fetch uploaded files: {str(e)}")
        return []
    finally:
        conn.close()

def get_analytics_summary() -> dict:
    """Calculates statistics for the dashboard visualization."""
    conn = get_db_connection()
    stats = {
        "total_files": 0,
        "total_storage_bytes": 0,
        "total_queries": 0,
        "avg_latency": 0.0,
        "thumbs_up": 0,
        "thumbs_down": 0,
        "recent_queries": []
    }
    try:
        cursor = conn.cursor()
        
        # 1. Files & Storage
        cursor.execute("SELECT COUNT(*), COALESCE(SUM(file_size), 0) FROM uploads")
        f_count, f_size = cursor.fetchone()
        stats["total_files"] = f_count
        stats["total_storage_bytes"] = f_size
        
        # 2. Queries Count & Latency
        cursor.execute("SELECT COUNT(*), COALESCE(AVG(latency), 0.0) FROM queries")
        q_count, q_latency = cursor.fetchone()
        stats["total_queries"] = q_count
        stats["avg_latency"] = float(q_latency)
        
        # 3. Feedback counts
        cursor.execute("SELECT COUNT(*) FROM feedback WHERE rating = 1")
        stats["thumbs_up"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM feedback WHERE rating = -1")
        stats["thumbs_down"] = cursor.fetchone()[0]
        
        # 4. Recent queries (last 5)
        cursor.execute("SELECT query_text, response_text, latency, timestamp FROM queries ORDER BY id DESC LIMIT 5")
        stats["recent_queries"] = [dict(row) for row in cursor.fetchall()]
        
    except Exception as e:
        logger.error(f"Failed to calculate analytics summary: {str(e)}")
    finally:
        conn.close()
    return stats
