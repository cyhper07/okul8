from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from ..core.db import get_db_connection
from ..core.templates import templates

router = APIRouter(
    prefix="/evaluation",
    tags=["evaluation"]
)

def get_current_user(request: Request):
    """JWT token'dan kullanıcı bilgilerini al"""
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


@router.get("/entry", response_class=HTMLResponse)
async def evaluation_entry_page(request: Request, class_id: int = None, type_id: int = None):
    """Değerlendirme girişi sayfası"""
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tüm sınıfları getir
    cursor.execute("SELECT * FROM classes ORDER BY grade_level, name")
    classes = cursor.fetchall()
    
    # Değerlendirme türlerini getir
    cursor.execute("SELECT * FROM evaluation_types ORDER BY name")
    evaluation_types = cursor.fetchall()
    
    students = []
    selected_class = None
    selected_type = None
    
    if class_id and type_id:
        # Seçili sınıfı getir
        cursor.execute("SELECT * FROM classes WHERE id = ?", (class_id,))
        selected_class = cursor.fetchone()
        
        # Seçili türü getir
        cursor.execute("SELECT * FROM evaluation_types WHERE id = ?", (type_id,))
        selected_type = cursor.fetchone()
        
        # Sınıftaki öğrencileri getir
        cursor.execute("""
            SELECT s.*
            FROM students s
            WHERE s.class_id = ? AND s.is_active = 1
            ORDER BY s.first_name, s.last_name
        """, (class_id,))
        students = cursor.fetchall()
    
    conn.close()
    
    return templates.TemplateResponse("evaluation/entry.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "classes": classes,
        "evaluation_types": evaluation_types,
        "students": students,
        "selected_class_id": class_id,
        "selected_type_id": type_id,
        "selected_class": selected_class,
        "selected_type": selected_type
    })

@router.post("/save")
async def save_evaluation(request: Request):
    """Değerlendirmeyi kaydet"""
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    form_data = await request.form()
    evaluation_name = form_data.get("evaluation_name")
    class_id = int(form_data.get("class_id"))
    type_id = int(form_data.get("type_id"))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user ID from database using email
    user_email = user.get("sub")  # JWT'de email "sub" olarak saklanıyor
    cursor.execute("SELECT id FROM users WHERE email = ?", (user_email,))
    user_row = cursor.fetchone()
    
    if not user_row:
        conn.close()
        return RedirectResponse(url="/login")
    
    user_id = user_row['id']
    
    # Değerlendirmeyi oluştur
    cursor.execute("""
        INSERT INTO evaluations (name, class_id, evaluation_type_id, created_by)
        VALUES (?, ?, ?, ?)
    """, (evaluation_name, class_id, type_id, user_id))
    
    evaluation_id = cursor.lastrowid
    
    # Öğrenci değerlendirmelerini kaydet
    cursor.execute("SELECT id FROM students WHERE class_id = ? AND is_active = 1", (class_id,))
    students = cursor.fetchall()
    
    for student in students:
        student_id = student['id']
        status_key = f"status_{student_id}"
        notes_key = f"notes_{student_id}"
        
        # Varsayılan olarak 'none', form'dan gelen değeri kullan
        status = form_data.get(status_key, "none")
        notes = form_data.get(notes_key, "")
        
        cursor.execute("""
            INSERT INTO evaluation_records (evaluation_id, student_id, status, notes)
            VALUES (?, ?, ?, ?)
        """, (evaluation_id, student_id, status, notes))
    
    conn.commit()
    conn.close()
    
    return RedirectResponse(url="/evaluation/records?success=1", status_code=303)


@router.get("/records", response_class=HTMLResponse)
async def evaluation_records(request: Request):
    """Kaydedilmiş değerlendirmeleri listele"""
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user ID from email
    user_email = user.get("sub")
    cursor.execute("SELECT id FROM users WHERE email = ?", (user_email,))
    user_row = cursor.fetchone()
    
    if not user_row:
        conn.close()
        return RedirectResponse(url="/login")
    
    user_id = user_row['id']
    
    # Kullanıcının değerlendirmelerini getir
    cursor.execute("""
        SELECT 
            e.id,
            e.name,
            e.created_at,
            c.name as class_name,
            et.name as type_name,
            COUNT(er.id) as student_count,
            SUM(CASE WHEN er.status = 'plus' THEN 1 ELSE 0 END) as plus_count,
            SUM(CASE WHEN er.status = 'minus' THEN 1 ELSE 0 END) as minus_count
        FROM evaluations e
        JOIN classes c ON e.class_id = c.id
        JOIN evaluation_types et ON e.evaluation_type_id = et.id
        LEFT JOIN evaluation_records er ON e.id = er.evaluation_id
        WHERE e.created_by = ?
        GROUP BY e.id
        ORDER BY e.created_at DESC
    """, (user_id,))
    
    evaluations = cursor.fetchall()
    conn.close()
    
    return templates.TemplateResponse("evaluation/records.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "evaluations": evaluations
    })


@router.get("/detail/{evaluation_id}", response_class=HTMLResponse)
async def evaluation_detail(request: Request, evaluation_id: int):
    """Değerlendirme detaylarını göster"""
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user ID from email
    user_email = user.get("sub")
    cursor.execute("SELECT id FROM users WHERE email = ?", (user_email,))
    user_row = cursor.fetchone()
    
    if not user_row:
        conn.close()
        return RedirectResponse(url="/login")
    
    user_id = user_row['id']
    
    # Değerlendirme bilgilerini getir
    cursor.execute("""
        SELECT 
            e.*,
            c.name as class_name,
            et.name as type_name,
            et.description as type_description
        FROM evaluations e
        JOIN classes c ON e.class_id = c.id
        JOIN evaluation_types et ON e.evaluation_type_id = et.id
        WHERE e.id = ? AND e.created_by = ?
    """, (evaluation_id, user_id))
    
    evaluation = cursor.fetchone()
    
    if not evaluation:
        conn.close()
        return RedirectResponse(url="/evaluation/records")
    
    # Öğrenci kayıtlarını getir
    cursor.execute("""
        SELECT 
            s.student_no,
            s.first_name,
            s.last_name,
            er.status,
            er.notes
        FROM evaluation_records er
        JOIN students s ON er.student_id = s.id
        WHERE er.evaluation_id = ?
        ORDER BY s.first_name, s.last_name
    """, (evaluation_id,))
    
    records = cursor.fetchall()
    conn.close()
    
    return templates.TemplateResponse("evaluation/detail.html", {
        "request": request,
        "user_name": user.get("name"),
        "user_role": user.get("role"),
        "user_permissions": user.get("permissions", {}),
        "evaluation": evaluation,
        "records": records
    })


@router.get("/export/{evaluation_id}")
async def export_evaluation_pdf(request: Request, evaluation_id: int):
    """Değerlendirmeyi PDF olarak indir"""
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    
    from ..services.report_service import generate_evaluation_pdf
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user ID from email
    user_email = user.get("sub")
    cursor.execute("SELECT id FROM users WHERE email = ?", (user_email,))
    user_row = cursor.fetchone()
    
    if not user_row:
        conn.close()
        return RedirectResponse(url="/login")
    
    user_id = user_row['id']
    
    # Değerlendirme bilgilerini getir
    cursor.execute("""
        SELECT 
            e.*,
            c.name as class_name,
            et.name as type_name,
            et.description as type_description
        FROM evaluations e
        JOIN classes c ON e.class_id = c.id
        JOIN evaluation_types et ON e.evaluation_type_id = et.id
        WHERE e.id = ? AND e.created_by = ?
    """, (evaluation_id, user_id))
    
    evaluation = cursor.fetchone()
    
    if not evaluation:
        conn.close()
        return RedirectResponse(url="/evaluation/records")
    
    # Öğrenci kayıtlarını getir
    cursor.execute("""
        SELECT 
            s.student_no,
            s.first_name,
            s.last_name,
            er.status,
            er.notes
        FROM evaluation_records er
        JOIN students s ON er.student_id = s.id
        WHERE er.evaluation_id = ?
        ORDER BY s.first_name, s.last_name
    """, (evaluation_id,))
    
    records = cursor.fetchall()
    conn.close()
    
    # PDF oluştur (BytesIO buffer döner)
    pdf_buffer = generate_evaluation_pdf(evaluation, records)
    
    # StreamingResponse ile buffer'ı döndür
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=degerlendirme_{evaluation['name']}_{evaluation_id}.pdf"
        }
    )
