from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from ..core.config import settings
from ..core.db import get_db_connection
from datetime import date
from ..core.templates import templates
from ..services.report_service import generate_attendance_pdf

router = APIRouter(prefix="/attendance", tags=["Attendance"])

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
async def attendance_page(request: Request, class_id: int = None, selected_date: str = None, success: bool = False):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    if not selected_date:
        selected_date = date.today().isoformat()

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get classes
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    students = []
    if class_id:
        # Get students and their attendance status for the selected date
        cursor.execute("""
            SELECT s.id, s.student_no, s.first_name, s.last_name, s.photo_path,
                   a.status as attendance_status
            FROM students s
            LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
            WHERE s.class_id = ? AND s.is_active = 1
            ORDER BY s.student_no
        """, (selected_date, class_id))
        students = cursor.fetchall()
    
    conn.close()

    return templates.TemplateResponse("attendance/take.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "classes": classes,
        "students": students,
        "selected_class_id": class_id,
        "selected_date": selected_date,
        "success": success
    })

@router.post("/save")
async def save_attendance(
    request: Request,
    class_id: int = Form(...),
    selected_date: str = Form(...)
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    form_data = await request.form()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Process each student's status
        for key, value in form_data.items():
            if key.startswith("status_"):
                student_id = int(key.split("_")[1])
                status = value
                
                # Check if record exists
                cursor.execute("""
                    SELECT id FROM attendance 
                    WHERE class_id = ? AND student_id = ? AND date = ?
                """, (class_id, student_id, selected_date))
                record = cursor.fetchone()
                
                if record:
                    cursor.execute("""
                        UPDATE attendance SET status = ? 
                        WHERE id = ?
                    """, (status, record[0]))
                else:
                    cursor.execute("""
                        INSERT INTO attendance (class_id, student_id, date, status)
                        VALUES (?, ?, ?, ?)
                    """, (class_id, student_id, selected_date, status))
        
        conn.commit()
    except Exception as e:
        print(f"Error saving attendance: {e}")
    finally:
        conn.close()
    
    return RedirectResponse(url=f"/attendance?class_id={class_id}&selected_date={selected_date}&success=True", status_code=303)

@router.get("/download/{class_id}/{date_str}")
async def download_attendance_pdf(request: Request, class_id: int, date_str: str):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get class name
    cursor.execute("SELECT name FROM classes WHERE id = ?", (class_id,))
    class_row = cursor.fetchone()
    class_name = class_row['name'] if class_row else "Bilinmeyen Sınıf"
    
    # Get students and status
    cursor.execute("""
        SELECT s.student_no, s.first_name, s.last_name,
               a.status as attendance_status
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
        WHERE s.class_id = ? AND s.is_active = 1
        ORDER BY s.student_no
    """, (date_str, class_id))
    students = cursor.fetchall()
    conn.close()
    
    pdf_buffer = generate_attendance_pdf(class_name, date_str, students)
    
    headers = {
        'Content-Disposition': f'attachment; filename="yoklama_{class_name}_{date_str}.pdf"'
    }
    
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers=headers)
