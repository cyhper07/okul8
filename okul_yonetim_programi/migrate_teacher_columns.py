import sqlite3
import sys
import os

# Add app directory to path so we can import config
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))
from core.config import settings

def migrate():
    conn = sqlite3.connect(settings.DB_PATH)
    cursor = conn.cursor()
    
    # Check if columns exist
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    
    # Add photo_path if it doesn't exist
    if 'photo_path' not in columns:
        print("Adding photo_path column...")
        cursor.execute("ALTER TABLE users ADD COLUMN photo_path TEXT")
        print("✓ photo_path column added")
    else:
        print("✓ photo_path column already exists")
    
    # Add permissions if it doesn't exist
    if 'permissions' not in columns:
        print("Adding permissions column...")
        cursor.execute("ALTER TABLE users ADD COLUMN permissions TEXT DEFAULT '{}'")
        print("✓ permissions column added")
    else:
        print("✓ permissions column already exists")
    
    conn.commit()
    conn.close()
    print("\nMigration completed successfully!")

if __name__ == "__main__":
    migrate()
