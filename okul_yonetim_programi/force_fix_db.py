import sqlite3
import os
import sys

# Add app to path
sys.path.append(os.getcwd())
from app.core.config import settings

def force_fix_db():
    db_path = settings.DB_PATH
    print(f"Force fixing database at {db_path}...", flush=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 1. Check current schema
        print("Checking current schema...", flush=True)
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='performance_scores'")
        current_schema = cursor.fetchone()
        if current_schema:
            print(f"Current Schema: {current_schema[0]}", flush=True)
        else:
            print("Table performance_scores not found!", flush=True)
            return

        # 2. Rename existing table
        print("Renaming existing table to performance_scores_backup...", flush=True)
        cursor.execute("DROP TABLE IF EXISTS performance_scores_backup") # Safety
        cursor.execute("ALTER TABLE performance_scores RENAME TO performance_scores_backup")
        
        # 3. Create new table WITHOUT unique constraint
        print("Creating new table...", flush=True)
        create_sql = """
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
        """
        cursor.execute(create_sql)
        
        # 4. Copy data
        print("Copying data from backup...", flush=True)
        cursor.execute("""
        INSERT INTO performance_scores (id, student_id, class_id, week_number, score, date, created_at)
        SELECT id, student_id, class_id, week_number, score, date, created_at
        FROM performance_scores_backup
        """)
        
        # 5. Verify new schema
        print("Verifying new schema...", flush=True)
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='performance_scores'")
        new_schema = cursor.fetchone()
        print(f"New Schema: {new_schema[0]}", flush=True)
        
        if "UNIQUE" in new_schema[0]:
            print("FAILURE: UNIQUE constraint still exists!", flush=True)
        else:
            print("SUCCESS: UNIQUE constraint removed.", flush=True)
            # Only drop backup if successful
            cursor.execute("DROP TABLE performance_scores_backup")
        
        conn.commit()
        print("Transaction committed.", flush=True)
        
    except Exception as e:
        print(f"Error during force fix: {e}", flush=True)
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    force_fix_db()
