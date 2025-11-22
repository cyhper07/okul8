from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.templates import templates

router = APIRouter(prefix="/grades", tags=["Grades"])

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    from jose import jwt
    try:
        scheme, _, param = token.partition(" ")
        payload = jwt.decode(param, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except:
        return None

@router.get("/", response_class=HTMLResponse)
async def list_grades(request: Request, class_id: int = None, subject_id: int = None):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get classes
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    subjects = []
    students = []
    
    if class_id:
        # Get subjects for this class
        cursor.execute("SELECT * FROM subjects WHERE class_id = ? ORDER BY name", (class_id,))
        subjects = cursor.fetchall()
        
        if subject_id:
            # Get students and their grades for this subject
            cursor.execute("""
                SELECT s.id, s.student_no, s.first_name, s.last_name, s.photo_path,
                       g.score, g.exam_name, g.id as grade_id
                FROM students s
                LEFT JOIN grades g ON s.id = g.student_id AND g.subject_id = ?
                WHERE s.class_id = ? AND s.is_active = 1
                ORDER BY s.student_no, g.exam_name
            """, (subject_id, class_id))
            raw_students = cursor.fetchall()
            
            # Group by student to handle multiple exams
            students_dict = {}
            for row in raw_students:
                s_id = row['id']
                if s_id not in students_dict:
                    students_dict[s_id] = {
                        'id': row['id'],
                        'student_no': row['student_no'],
                        'first_name': row['first_name'],
                        'last_name': row['last_name'],
                        'photo_path': row['photo_path'],
                        'grades': []
                    }
                if row['score'] is not None:
                    students_dict[s_id]['grades'].append({
                        'id': row['grade_id'],
                        'exam_name': row['exam_name'],
                        'score': row['score']
                    })
            students = list(students_dict.values())

    conn.close()

    return templates.TemplateResponse("grades/list.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "classes": classes,
        "subjects": subjects,
        "students": students,
        "selected_class_id": class_id,
        "selected_subject_id": subject_id
    })

@router.post("/add")
async def add_grade(
    request: Request,
    student_id: int = Form(...),
    subject_id: int = Form(...),
    exam_name: str = Form(...),
    score: int = Form(...)
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check if grade exists for this exam
        cursor.execute("""
            SELECT id FROM grades 
            WHERE student_id = ? AND subject_id = ? AND exam_name = ?
        """, (student_id, subject_id, exam_name))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute("""
                UPDATE grades SET score = ? 
                WHERE id = ?
            """, (score, existing[0]))
        else:
            cursor.execute("""
                INSERT INTO grades (student_id, subject_id, exam_name, score)
                VALUES (?, ?, ?, ?)
            """, (student_id, subject_id, exam_name, score))
        conn.commit()
    except Exception as e:
        print(f"Error adding grade: {e}")
    finally:
        conn.close()
    
    # Redirect back to the list with filters
    cursor = get_db_connection().cursor()
    cursor.execute("SELECT class_id FROM subjects WHERE id = ?", (subject_id,))
    class_id = cursor.fetchone()[0]
    
    return RedirectResponse(url=f"/grades?class_id={class_id}&subject_id={subject_id}", status_code=303)
