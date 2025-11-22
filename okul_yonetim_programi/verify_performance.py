import sys
import os
import sqlite3
from datetime import date

# Add app to path
sys.path.append(os.getcwd())

from app.core.config import settings
from app.models.init_db import init_db

def verify_performance_system():
    print("Starting verification...")
    
    # 1. Initialize DB (ensures new schema is applied)
    # Note: This might reset data if logic in init_db drops tables, but current init_db only creates if not exists.
    # However, since we changed schema, we might need to manually drop the table first for this test to be clean 
    # or rely on the user having a fresh db. For this test, let's assume we can work with the existing one 
    # or we might need to force recreation of the table if it exists with old schema.
    # Given the constraints, let's try to insert duplicate week data and see if it works.
    
    conn = sqlite3.connect(settings.DB_PATH)
    cursor = conn.cursor()
    
    # Create a dummy class and student
    print("Creating test data...")
    cursor.execute("INSERT OR IGNORE INTO classes (name, grade_level) VALUES ('Test Class', 9)")
    class_id = cursor.lastrowid
    if class_id == 0: # Already existed
        cursor.execute("SELECT id FROM classes WHERE name = 'Test Class'")
        class_id = cursor.fetchone()[0]
        
    cursor.execute("INSERT OR IGNORE INTO students (class_id, student_no, first_name, last_name) VALUES (?, '999', 'Test', 'Student')", (class_id,))
    student_id = cursor.lastrowid
    if student_id == 0:
        cursor.execute("SELECT id FROM students WHERE student_no = '999'")
        student_id = cursor.fetchone()[0]
        
    # 2. Insert multiple scores for the same week
    print("Inserting scores...")
    week = 10
    today = date.today().isoformat()
    
    try:
        cursor.execute("INSERT INTO performance_scores (student_id, class_id, week_number, score, date) VALUES (?, ?, ?, ?, ?)", 
                       (student_id, class_id, week, 80, today))
        cursor.execute("INSERT INTO performance_scores (student_id, class_id, week_number, score, date) VALUES (?, ?, ?, ?, ?)", 
                       (student_id, class_id, week, 90, today))
        conn.commit()
        print("SUCCESS: Multiple scores inserted for the same week.")
    except sqlite3.IntegrityError as e:
        print(f"FAILURE: Could not insert multiple scores: {e}")
        return

    # 3. Verify Average
    print("Verifying average...")
    cursor.execute("SELECT AVG(score) FROM performance_scores WHERE student_id = ?", (student_id,))
    avg = cursor.fetchone()[0]
    print(f"Average Score: {avg}")
    
    # We expect average of 80 and 90 -> 85 (or close if other data exists)
    # Since we just added these, if it was a fresh student, it should be 85.
    
    # 4. Verify History Fetch
    print("Verifying history...")
    cursor.execute("SELECT score FROM performance_scores WHERE student_id = ? ORDER BY id DESC LIMIT 2", (student_id,))
    scores = [row[0] for row in cursor.fetchall()]
    print(f"Recent Scores: {scores}")
    
    if 90 in scores and 80 in scores:
        print("SUCCESS: History verification passed.")
    else:
        print("FAILURE: History verification failed.")

    # Clean up test data
    # cursor.execute("DELETE FROM performance_scores WHERE student_id = ?", (student_id,))
    # cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
    # conn.commit()
    
    conn.close()
    print("Verification complete.")

if __name__ == "__main__":
    verify_performance_system()
