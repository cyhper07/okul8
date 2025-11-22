import sqlite3
import os
import sys

# Add app to path
sys.path.append(os.getcwd())
from app.core.config import settings

def migrate_db():
    print(f"Migrating database at {settings.DB_PATH}...", flush=True)
    
    conn = sqlite3.connect(settings.DB_PATH)
    cursor = conn.cursor()
    
    try:
        # 1. Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='performance_scores'")
        if not cursor.fetchone():
            print("Table 'performance_scores' does not exist. Nothing to migrate.", flush=True)
            return

        # 2. Rename existing table
        print("Renaming existing table...", flush=True)
        cursor.execute("ALTER TABLE performance_scores RENAME TO performance_scores_old")
        
        # 3. Create new table WITHOUT unique constraint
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
        
        # 4. Copy data
        print("Copying data...", flush=True)
        cursor.execute("""
        INSERT INTO performance_scores (id, student_id, class_id, week_number, score, date, created_at)
        SELECT id, student_id, class_id, week_number, score, date, created_at
        FROM performance_scores_old
        """)
        
        # 5. Drop old table
        print("Dropping old table...", flush=True)
        cursor.execute("DROP TABLE performance_scores_old")
        
        conn.commit()
        print("Migration completed successfully!", flush=True)
        
    except Exception as e:
        print(f"Migration failed: {e}", flush=True)
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_db()
