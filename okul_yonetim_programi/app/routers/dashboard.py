from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.templates import templates
from jose import jwt

router = APIRouter()

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    
    try:
        scheme, _, param = token.partition(" ")
        payload = jwt.decode(param, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except:
        return None

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Stats
        cursor.execute("SELECT COUNT(*) FROM students WHERE is_active=1")
        student_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM classes")
        class_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE role='teacher' AND is_active=1")
        teacher_count = cursor.fetchone()[0]
        
        # Recent Activity (Live Feed)
        cursor.execute("""
            SELECT 
                er.id,
                er.status,
                er.notes,
                er.created_at,
                s.first_name,
                s.last_name,
                s.photo_path,
                c.name as class_name,
                et.name as type_name,
                u.full_name as teacher_name
            FROM evaluation_records er
            JOIN students s ON er.student_id = s.id
            JOIN classes c ON s.class_id = c.id
            JOIN evaluations e ON er.evaluation_id = e.id
            JOIN evaluation_types et ON e.evaluation_type_id = et.id
            JOIN users u ON e.created_by = u.id
            ORDER BY er.created_at DESC
            LIMIT 12
        """)
        rows = cursor.fetchall()
        
        # Convert rows to dicts and parse datetime
        from datetime import datetime
        recent_activities = []
        for row in rows:
            activity = dict(row)
            if isinstance(activity['created_at'], str):
                try:
                    # Try parsing with seconds
                    activity['created_at'] = datetime.strptime(activity['created_at'], '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    try:
                        # Try parsing without seconds or other formats if needed
                        activity['created_at'] = datetime.strptime(activity['created_at'], '%Y-%m-%d %H:%M')
                    except ValueError:
                        pass # Keep as string if parsing fails
            recent_activities.append(activity)
        
    finally:
        conn.close()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user_name": user.get("name", "Kullanıcı"),
        "user_role": user.get("role", "teacher"),
        "user_permissions": user.get("permissions", {}),
        "stats": {
            "students": student_count,
            "classes": class_count,
            "teachers": teacher_count
        },
        "recent_activities": recent_activities
    })
