"""
PSB Database initialization and schema management.
"""

import sqlite3
from pathlib import Path
import os


def init_db(db_path: str = None) -> sqlite3.Connection:
    """Initialize database with all schemas."""
    if db_path is None:
        from psb.config import config
        db_path = config.db_path
    
    # Create parent directories
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Load and execute all .sql files
    schema_dir = Path(__file__).parent / 'schemas'
    sql_files = sorted(schema_dir.glob('*.sql'))
    
    print(f"Initializing database at {db_path}")
    for sql_file in sql_files:
        if sql_file.name.startswith('_'):  # Skip special files
            continue
        
        with open(sql_file, 'r') as f:
            sql = f.read()
            try:
                cursor.executescript(sql)
                print(f"  ✓ {sql_file.name}")
            except Exception as e:
                print(f"  ✗ {sql_file.name}: {e}")
    
    conn.commit()
    print("✓ Database initialized")
    return conn


def get_db(db_path: str = None) -> sqlite3.Connection:
    """Get or create database connection."""
    if db_path is None:
        from psb.config import config
        db_path = config.db_path
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
