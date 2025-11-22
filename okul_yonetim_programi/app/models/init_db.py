from ..core.db import get_db_connection
from ..core.security import get_password_hash

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users Table (Admin & Teachers)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('admin', 'teacher')),
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Classes Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        grade_level INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER NOT NULL,
        student_no TEXT NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        photo_path TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (class_id) REFERENCES classes (id) ON DELETE CASCADE,
        UNIQUE(class_id, student_no)
    )
    """)

    # Attendance Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        date DATE NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('present', 'absent', 'late', 'excused')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (class_id) REFERENCES classes (id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
        UNIQUE(class_id, student_id, date)
    )
    """)

    # Performance Scores Table (replaces subjects and grades)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS performance_scores (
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
    
    # Evaluation Types Table (Ödev, Ders İçi Proje, etc.)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluation_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Evaluations Table (Saved evaluation sessions)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        class_id INTEGER NOT NULL,
        evaluation_type_id INTEGER NOT NULL,
        created_by INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (class_id) REFERENCES classes (id) ON DELETE CASCADE,
        FOREIGN KEY (evaluation_type_id) REFERENCES evaluation_types (id),
        FOREIGN KEY (created_by) REFERENCES users (id)
    )
    """)
    
    # Evaluation Records Table (Individual student evaluations)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluation_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        evaluation_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('plus', 'minus', 'none')),
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (evaluation_id) REFERENCES evaluations (id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE
    )
    """)
    
    # Insert default evaluation types
    cursor.execute("SELECT COUNT(*) as count FROM evaluation_types")
    if cursor.fetchone()['count'] == 0:
        default_types = [
            ("ÖDEV", "Ev ödevi değerlendirmesi"),
            ("DERS İÇİ PROJE", "Sınıf içi proje çalışması"),
            ("SINIF KATILIMI", "Derse katılım değerlendirmesi"),
            ("PROJE ÇALIŞMASI", "Genel proje çalışması"),
            ("SUNUM", "Sunu değerlendirmesi"),
            ("ARAŞTIRMA", "Araştırma çalışması değerlendirmesi")
        ]
        cursor.executemany(
            "INSERT INTO evaluation_types (name, description) VALUES (?, ?)",
            default_types
        )
        print("Default evaluation types created")

    # Create Default Admin User
    cursor.execute("SELECT id FROM users WHERE email = ?", ("admin@okul.com",))
    if not cursor.fetchone():
        admin_pass = get_password_hash("123456")
        cursor.execute("""
        INSERT INTO users (email, password_hash, full_name, role)
        VALUES (?, ?, ?, ?)
        """, ("admin@okul.com", admin_pass, "Sistem Yöneticisi", "admin"))
        print("Admin user created: admin@okul.com / 123456")

    conn.commit()
    conn.close()
    print("Database initialized successfully!")

if __name__ == "__main__":
    init_db()
