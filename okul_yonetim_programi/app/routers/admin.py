from fastapi import APIRouter, Request, Form, Depends, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
import json
import os
import shutil
from ..core.config import settings
from ..core.db import get_db_connection
from ..core.security import get_password_hash
from ..core.templates import templates

router = APIRouter(prefix="/admin", tags=["Admin"])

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

def admin_required(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Yetkisiz Erişim")
    return user

@router.get("/teachers", response_class=HTMLResponse)
async def list_teachers(request: Request):
    try:
        user = admin_required(request)
    except HTTPException:
        return RedirectResponse(url="/dashboard") # Or error page

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'teacher' ORDER BY created_at DESC")
    teachers = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("admin/teachers.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "teachers": teachers
    })

@router.post("/teachers/add")
async def add_teacher(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    try:
        admin_required(request)
    except HTTPException:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        hashed_pw = get_password_hash(password)
        cursor.execute("""
            INSERT INTO users (full_name, email, password_hash, role)
            VALUES (?, ?, ?, 'teacher')
        """, (full_name, email, hashed_pw))
        conn.commit()
    except Exception as e:
        # Handle duplicate email etc.
        print(f"Error adding teacher: {e}")
    finally:
        conn.close()
    
    return RedirectResponse(url="/admin/teachers", status_code=303)

@router.post("/teachers/delete/{user_id}")
async def delete_teacher(request: Request, user_id: int):
    try:
        admin_required(request)
    except HTTPException:
        return RedirectResponse(url="/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = ? AND role = 'teacher'", (user_id,))
    conn.commit()
    conn.close()
    
    return RedirectResponse(url="/admin/teachers", status_code=303)

@router.post("/teachers/{user_id}/photo")
async def upload_teacher_photo(request: Request, user_id: int, photo: UploadFile = File(...)):
    try:
        admin_required(request)
    except HTTPException:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    # Create uploads directory if it doesn't exist
    uploads_dir = os.path.join(settings.STATIC_DIR, "uploads", "teachers")
    os.makedirs(uploads_dir, exist_ok=True)
    
    # Save file with unique name
    file_extension = os.path.splitext(photo.filename)[1]
    file_name = f"teacher_{user_id}{file_extension}"
    file_path = os.path.join(uploads_dir, file_name)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(photo.file, buffer)
    
    # Update database
    relative_path = f"/static/uploads/teachers/{file_name}"
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET photo_path = ? WHERE id = ?", (relative_path, user_id))
    conn.commit()
    conn.close()
    
    return {"success": True, "photo_path": relative_path}

@router.post("/teachers/{user_id}/permissions")
async def update_teacher_permissions(
    request: Request,
    user_id: int,
    permissions: str = Form(...)
):
    try:
        admin_required(request)
    except HTTPException:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET permissions = ? WHERE id = ?", (permissions, user_id))
    conn.commit()
    conn.close()
    
    return RedirectResponse(url="/admin/teachers", status_code=303)

@router.post("/teachers/{user_id}/toggle-status")
async def toggle_teacher_status(request: Request, user_id: int):
    try:
        admin_required(request)
    except HTTPException:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get current status
    cursor.execute("SELECT is_active FROM users WHERE id = ?", (user_id,))
    result = cursor.fetchone()
    if not result:
        conn.close()
        raise HTTPException(status_code=404, detail="Teacher not found")
    
    # Toggle status
    new_status = 0 if result['is_active'] else 1
    cursor.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, user_id))
    conn.commit()
    conn.close()
    
    return {"success": True, "is_active": new_status}

