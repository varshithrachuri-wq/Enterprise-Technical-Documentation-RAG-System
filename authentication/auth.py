import sqlite3
import hashlib
import os
import logging
from datetime import datetime
from config.config import Config

logger = logging.getLogger("Auth")

def get_db_connection():
    """Establishes a thread-safe connection to the SQLite database."""
    conn = sqlite3.connect(Config.SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_auth_db():
    """Initializes the users table in SQLite if it does not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        logger.info("Authentication tables verified/initialized.")
    except Exception as e:
        logger.error(f"Error initializing auth database: {str(e)}")
    finally:
        conn.close()

# Initialize DB on import
init_auth_db()

def generate_salt() -> bytes:
    """Generates a secure random salt."""
    return os.urandom(16)

def hash_password(password: str, salt: bytes = None) -> tuple[str, str]:
    """
    Hashes the password using PBKDF2 HMAC SHA-256.
    Returns: (hex_hash, hex_salt)
    """
    if salt is None:
        salt = generate_salt()
    
    # Run PBKDF2
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        100000  # number of iterations
    )
    
    return key.hex(), salt.hex()

def signup_user(username: str, email: str, password: str) -> tuple[bool, str]:
    """
    Registers a new user.
    Returns: (success_bool, message_str)
    """
    if not username or not email or not password:
        return False, "All fields are required."
    
    username = username.strip()
    email = email.strip()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check if user already exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            return False, "Username already exists."
        
        # Hash password
        password_hash, salt_hex = hash_password(password)
        
        # Insert user
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, salt) VALUES (?, ?, ?, ?)",
            (username, email, password_hash, salt_hex)
        )
        conn.commit()
        logger.info(f"User '{username}' registered successfully.")
        return True, "User registered successfully."
    except Exception as e:
        logger.error(f"Error during signup: {str(e)}")
        return False, f"Registration failed due to a database error: {str(e)}"
    finally:
        conn.close()

def login_user(username: str, password: str) -> tuple[dict | None, str]:
    """
    Authenticates a user.
    Returns: (user_dict_or_none, message_str)
    """
    if not username or not password:
        return None, "Username and password are required."
        
    username = username.strip()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        
        if not row:
            return None, "Invalid username or password."
            
        # Extract credentials
        user_id = row['id']
        email = row['email']
        db_hash = row['password_hash']
        db_salt_hex = row['salt']
        
        # Verify password
        salt = bytes.fromhex(db_salt_hex)
        check_hash, _ = hash_password(password, salt)
        
        if check_hash == db_hash:
            logger.info(f"User '{username}' logged in.")
            return {
                "id": user_id,
                "username": username,
                "email": email
            }, "Login successful."
        else:
            return None, "Invalid username or password."
            
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        return None, f"Login failed due to a database error: {str(e)}"
    finally:
        conn.close()
