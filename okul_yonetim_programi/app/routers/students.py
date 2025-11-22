from fastapi import APIRouter, Request, Form, Depends, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.templates import templates
import os
import shutil

router = APIRouter(prefix="/students", tags=["Students"])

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
async def list_students(request: Request, class_id: int = None):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get classes for filter
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    # Get students
    query = """
        SELECT s.*, c.name as class_name 
        FROM students s 
        JOIN classes c ON s.class_id = c.id 
        WHERE s.is_active = 1
    """
    params = []
    
    if class_id:
        query += " AND s.class_id = ?"
        params.append(class_id)
        
    query += " ORDER BY s.first_name, s.last_name"
    
    cursor.execute(query, params)
    students = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("students/list.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "students": students,
        "classes": classes,
        "selected_class_id": class_id
    })

@router.get("/{student_id}")
async def student_detail(request: Request, student_id: int):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get student details
    cursor.execute("""
        SELECT s.*, c.name as class_name, c.grade_level
        FROM students s
        JOIN classes c ON s.class_id = c.id
        WHERE s.id = ?
    """, (student_id,))
    student = cursor.fetchone()
    
    if not student:
        conn.close()
        return RedirectResponse(url="/students")
    
    # Get performance scores and calculate student score
    cursor.execute("""
        SELECT AVG(score) as avg_score, COUNT(*) as score_count
        FROM performance_scores
        WHERE student_id = ?
    """, (student_id,))
    score_result = cursor.fetchone()
    student_score = round(score_result['avg_score'], 1) if score_result['avg_score'] else 0
    total_weeks = score_result['score_count'] if score_result['score_count'] else 0
    
    # Get all performance scores for display
    cursor.execute("""
        SELECT week_number, score, date
        FROM performance_scores
        WHERE student_id = ?
        ORDER BY week_number DESC
    """, (student_id,))
    performance_scores = cursor.fetchall()
    
    # Get attendance records (last 30 days)
    cursor.execute("""
        SELECT date, status
        FROM attendance
        WHERE student_id = ?
        ORDER BY date DESC
        LIMIT 30
    """, (student_id,))
    attendance_records = cursor.fetchall()
    
    # Calculate attendance stats
    total_days = len(attendance_records)
    present_days = sum(1 for r in attendance_records if r['status'] == 'present')
    absent_days = sum(1 for r in attendance_records if r['status'] == 'absent')
    late_days = sum(1 for r in attendance_records if r['status'] == 'late')
    
    conn.close()
    
    return templates.TemplateResponse("students/detail.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "student": student,
        "student_score": student_score,
        "total_weeks": total_weeks,
        "performance_scores": performance_scores,
        "attendance_records": attendance_records,
        "attendance_stats": {
            "total": total_days,
            "present": present_days,
            "absent": absent_days,
            "late": late_days,
            "attendance_rate": round((present_days / total_days * 100) if total_days > 0 else 0, 1)
        }
    })

@router.post("/add")
async def add_student(
    request: Request,
    first_name: str = Form(...),
    last_name: str = Form(...),
    student_no: str = Form(...),
    class_id: int = Form(...)
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO students (first_name, last_name, student_no, class_id) 
            VALUES (?, ?, ?, ?)
        """, (first_name, last_name, student_no, class_id))
        conn.commit()
    except Exception as e:
        print(f"Error adding student: {e}")
    finally:
        conn.close()
    
    return RedirectResponse(url=f"/students?class_id={class_id}", status_code=303)
