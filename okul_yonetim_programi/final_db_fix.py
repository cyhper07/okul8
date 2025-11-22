import sqlite3

conn = sqlite3.connect('data/school_v2.db')
cursor = conn.cursor()

print("Fixing database schema...")

# Drop backup if exists
cursor.execute("DROP TABLE IF EXISTS performance_scores_backup")

# Rename current table
cursor.execute("ALTER TABLE performance_scores RENAME TO performance_scores_old")

# Create new table WITHOUT unique constraint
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

# Copy all data
cursor.execute("""
INSERT INTO performance_scores (id, student_id, class_id, week_number, score, date, created_at)
SELECT id, student_id, class_id, week_number, score, date, created_at
FROM performance_scores_old
""")

# Drop old table
cursor.execute("DROP TABLE performance_scores_old")

conn.commit()

# Verify
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='performance_scores'")
schema = cursor.fetchone()[0]
print("\nNew schema:")
print(schema)

if "UNIQUE" in schema:
    print("\nERROR: UNIQUE constraint still exists!")
else:
    print("\nSUCCESS: UNIQUE constraint removed!")

conn.close()
