import sqlite3
import os
import sys

# Add app to path
sys.path.append(os.getcwd())
from app.core.config import settings

def fix_db():
    print(f"Fixing database at {settings.DB_PATH}...", flush=True)
    
    conn = sqlite3.connect(settings.DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check current schema
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='performance_scores'")
        schema = cursor.fetchone()
        if schema:
            print(f"Current schema: {schema[0]}", flush=True)
            if "UNIQUE" not in schema[0]:
                print("Schema looks correct (no UNIQUE constraint).", flush=True)
                # return # Force run anyway to be sure
        
        # Rename
        print("Renaming table...", flush=True)
        cursor.execute("ALTER TABLE performance_scores RENAME TO performance_scores_temp_fix")
        
        # Create new
        print("Creating new table...", flush=True)
        cursor.execute("""
        CREATE TABLE performance_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            class_id INTEGER NOT NULL,
            week_number INTEGER NOT NULL,
            score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
            date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
            FOREIGN KEY (class_id) REFERENCES classes (id) ON DELETE CASCADE
        )
        """)
        
        # Copy
        print("Copying data...", flush=True)
        cursor.execute("""
        INSERT INTO performance_scores (id, student_id, class_id, week_number, score, date, created_at)
        SELECT id, student_id, class_id, week_number, score, date, created_at
        FROM performance_scores_temp_fix
        """)
        
        # Drop old
        print("Dropping old table...", flush=True)
        cursor.execute("DROP TABLE performance_scores_temp_fix")
        
        conn.commit()
        print("Database fixed successfully!", flush=True)
        
    except Exception as e:
        print(f"Error: {e}", flush=True)
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    fix_db()
