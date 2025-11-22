from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.db import get_db_connection
from ..core.templates import templates
from datetime import datetime, date

router = APIRouter(prefix="/performance", tags=["Performance"])

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    from jose import jwt
    from ..core.config import settings
    try:
        scheme, _, param = token.partition(" ")
        payload = jwt.decode(param, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except:
        return None

def get_week_number():
    """Get current week number of the year"""
    return datetime.now().isocalendar()[1]

@router.get("/", response_class=HTMLResponse)
async def performance_score_page(request: Request, class_id: int = None):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all classes
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    students = []
    current_week = get_week_number()
    
    if class_id:
        # Get students in selected class with their current scores
        cursor.execute("""
            SELECT s.*
            FROM students s
            WHERE s.class_id = ? AND s.is_active = 1
            ORDER BY s.first_name, s.last_name
        """, (class_id,))
        students = cursor.fetchall()
        
        # Get each student's average score
        for i, student in enumerate(students):
            # Get average score (all entries)
            cursor.execute("""
                SELECT AVG(score) as avg_score
                FROM performance_scores
                WHERE student_id = ?
            """, (student['id'],))
            avg_result = cursor.fetchone()
            students[i] = dict(student)
            students[i]['student_score'] = round(avg_result['avg_score'], 1) if avg_result['avg_score'] else 0
            # No longer fetching 'this_week_score' as we want empty inputs
    
    conn.close()
    
    return templates.TemplateResponse("performance/score.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "classes": classes,
        "students": students,
        "selected_class_id": class_id,
        "current_week": current_week,
        "current_date": date.today().isoformat()
    })

@router.post("/save")
async def save_performance_scores(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    form_data = await request.form()
    class_id = int(form_data.get("class_id"))
    week_number = int(form_data.get("week_number"))
    score_date = form_data.get("date")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all students in the class
    cursor.execute("SELECT id FROM students WHERE class_id = ? AND is_active = 1", (class_id,))
    students = cursor.fetchall()
    
    for student in students:
        student_id = student['id']
        score_key = f"score_{student_id}"
        
        if score_key in form_data and form_data[score_key]:
            score = int(form_data[score_key])
            
            # Validate score
            if 0 <= score <= 100:
                # Always INSERT a new record
                cursor.execute("""
                    INSERT INTO performance_scores (student_id, class_id, week_number, score, date)
                    VALUES (?, ?, ?, ?, ?)
                """, (student_id, class_id, week_number, score, score_date))
    
    conn.commit()
    conn.close()
    
    return RedirectResponse(url=f"/performance?class_id={class_id}&success=1", status_code=303)

@router.get("/history/{student_id}")
async def get_student_history(student_id: int, request: Request):
    user = get_current_user(request)
    if not user:
        return {"error": "Unauthorized"}
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, score, date, week_number 
        FROM performance_scores 
        WHERE student_id = ? 
        ORDER BY date DESC, created_at DESC
    """, (student_id,))
    history = cursor.fetchall()
    
    # Calculate average
    cursor.execute("SELECT AVG(score) as avg FROM performance_scores WHERE student_id = ?", (student_id,))
    avg_result = cursor.fetchone()
    average = round(avg_result['avg'], 1) if avg_result['avg'] else 0
    
    conn.close()
    
    return {
        "history": [dict(row) for row in history],
        "average": average
    }

@router.post("/update/{score_id}")
async def update_score(score_id: int, request: Request):
    user = get_current_user(request)
    if not user:
        return {"error": "Unauthorized"}
    
    data = await request.json()
    new_score = data.get("score")
    
    if new_score is None or not (0 <= int(new_score) <= 100):
        return {"error": "Invalid score"}
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE performance_scores SET score = ? WHERE id = ?", (new_score, score_id))
    conn.commit()
    conn.close()
    
    return {"success": True}
