from fastapi import APIRouter, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from ..core.db import get_db_connection
from ..core.security import verify_password, create_access_token
from ..core.config import settings
from ..core.templates import templates
import os

router = APIRouter()

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()

    if not user or not verify_password(password, user["password_hash"]):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Hatalı e-posta veya şifre"
        })

    if not user["is_active"]:
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Hesabınız pasif durumdadır."
        })

    # Parse permissions from database
    permissions = {}
    if user["permissions"]:
        try:
            import json
            permissions = json.loads(user["permissions"])
        except:
            permissions = {}
    
    # Create Token with permissions
    access_token = create_access_token(data={
        "sub": user["email"], 
        "role": user["role"], 
        "name": user["full_name"],
        "permissions": permissions
    })
    
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("access_token")
    return response
