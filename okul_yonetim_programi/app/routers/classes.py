from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.templates import templates

router = APIRouter(prefix="/classes", tags=["Classes"])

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
async def list_classes(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get classes with student counts
    cursor.execute("""
        SELECT c.*, COUNT(s.id) as student_count 
        FROM classes c 
        LEFT JOIN students s ON c.id = s.class_id 
        GROUP BY c.id 
        ORDER BY c.grade_level, c.name
    """)
    classes = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("classes/list.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "classes": classes
    })

@router.post("/add")
async def add_class(request: Request, name: str = Form(...), grade_level: int = Form(...)):
    user = get_current_user(request)
    if not user: # Add role check if needed
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO classes (name, grade_level) VALUES (?, ?)", (name, grade_level))
        conn.commit()
    except Exception as e:
        print(f"Error adding class: {e}")
    finally:
        conn.close()
    
    return RedirectResponse(url="/classes", status_code=303)

@router.get("/success", response_class=HTMLResponse)
async def class_success_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all classes
    cursor.execute("SELECT id, name FROM classes ORDER BY name")
    classes = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("classes/success.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "classes": classes
    })

@router.get("/success/download/{class_id}")
async def download_class_success_pdf(request: Request, class_id: int):
    from fastapi.responses import StreamingResponse
    from ..services.report_service import generate_class_success_pdf
    
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get class name
    cursor.execute("SELECT name FROM classes WHERE id = ?", (class_id,))
    class_row = cursor.fetchone()
    if not class_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Class not found")
    
    class_name = class_row['name']
    
    # Get students with average performance scores, ranked from highest to lowest
    cursor.execute("""
        SELECT s.student_no, s.first_name, s.last_name,
               COALESCE(ROUND(AVG(ps.score), 2), 0) as avg_score
        FROM students s
        LEFT JOIN performance_scores ps ON s.id = ps.student_id
        WHERE s.class_id = ? AND s.is_active = 1
        GROUP BY s.id
        ORDER BY avg_score DESC, s.student_no ASC
    """, (class_id,))
    students = cursor.fetchall()
    conn.close()
    
    # Generate PDF
    pdf_buffer = generate_class_success_pdf(class_name, students)
    
    headers = {
        'Content-Disposition': f'attachment; filename="sinif_basari_{class_name}.pdf"'
    }
    
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers=headers)
