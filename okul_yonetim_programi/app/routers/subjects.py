from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.templates import templates

router = APIRouter(prefix="/subjects", tags=["Subjects"])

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
async def list_subjects(request: Request, class_id: int = None):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get classes for filter/add
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    # Get subjects
    query = """
        SELECT s.*, c.name as class_name 
        FROM subjects s 
        JOIN classes c ON s.class_id = c.id 
    """
    params = []
    
    if class_id:
        query += " WHERE s.class_id = ?"
        params.append(class_id)
        
    query += " ORDER BY c.grade_level, c.name, s.name"
    
    cursor.execute(query, params)
    subjects = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("subjects/list.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "subjects": subjects,
        "classes": classes,
        "selected_class_id": class_id
    })

@router.post("/add")
async def add_subject(
    request: Request,
    name: str = Form(...),
    class_id: int = Form(...)
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO subjects (name, class_id) VALUES (?, ?)", (name, class_id))
        conn.commit()
    except Exception as e:
        print(f"Error adding subject: {e}")
    finally:
        conn.close()
    
    return RedirectResponse(url="/subjects", status_code=303)
