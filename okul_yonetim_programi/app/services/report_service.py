from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import HRFlowable
import io
import os
import urllib.request

def register_turkish_fonts():
    """Register fonts that support Turkish characters"""
    try:
        # Try to download and register DejaVu Sans font if not already registered
        font_dir = os.path.join(os.path.dirname(__file__), 'fonts')
        os.makedirs(font_dir, exist_ok=True)
        
        font_path = os.path.join(font_dir, 'DejaVuSans.ttf')
        font_bold_path = os.path.join(font_dir, 'DejaVuSans-Bold.ttf')
        
        # URLs for DejaVu Sans fonts
        # We will download the zip release which is more reliable
        import zipfile
        import ssl
        
        # Create unverified context to avoid SSL errors
        ssl_context = ssl._create_unverified_context()
        
        if not os.path.exists(font_path) or not os.path.exists(font_bold_path):
            print("Downloading fonts zip from GitHub releases...")
            zip_url = "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/dejavu-fonts-ttf-2.37.zip"
            zip_path = os.path.join(font_dir, "fonts.zip")
            
            try:
                req = urllib.request.Request(
                    zip_url, 
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                with urllib.request.urlopen(req, context=ssl_context) as response, open(zip_path, 'wb') as out_file:
                    out_file.write(response.read())
                
                print("Extracting fonts...")
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    # Find the correct files in the zip (they might be in a subdirectory)
                    for file in zip_ref.namelist():
                        if file.endswith('DejaVuSans.ttf') and 'Condensed' not in file: # Avoid condensed versions
                            print(f"Extracting {file} to {font_path}")
                            with zip_ref.open(file) as source, open(font_path, 'wb') as target:
                                target.write(source.read())
                        elif file.endswith('DejaVuSans-Bold.ttf') and 'Condensed' not in file:
                            print(f"Extracting {file} to {font_bold_path}")
                            with zip_ref.open(file) as source, open(font_bold_path, 'wb') as target:
                                target.write(source.read())
                
                # Cleanup zip
                if os.path.exists(zip_path):
                    os.remove(zip_path)
                    
            except Exception as e:
                print(f"Failed to download/extract zip: {e}")
                # Fallback to raw URLs if zip fails (using raw.githubusercontent.com)
                print("Trying fallback to raw URLs...")
                fallback_urls = {
                    font_path: 'https://raw.githubusercontent.com/dejavu-fonts/dejavu-fonts/master/ttf/DejaVuSans.ttf',
                    font_bold_path: 'https://raw.githubusercontent.com/dejavu-fonts/dejavu-fonts/master/ttf/DejaVuSans-Bold.ttf'
                }
                
                for path, url in fallback_urls.items():
                    if not os.path.exists(path):
                        try:
                            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                            with urllib.request.urlopen(req, context=ssl_context) as response, open(path, 'wb') as out_file:
                                out_file.write(response.read())
                        except Exception as e2:
                            print(f"Fallback failed for {url}: {e2}")

        # Register fonts
        if os.path.exists(font_path) and os.path.exists(font_bold_path):
            pdfmetrics.registerFont(TTFont('DejaVu', font_path))
            pdfmetrics.registerFont(TTFont('DejaVu-Bold', font_bold_path))
            return True
        else:
            print("Font files still missing after download attempts")
            return False
            
    except Exception as e:
        print(f"Font registration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_attendance_pdf(class_name, date_str, students, school_name="E-SINIF V2"):
    """
    Generates a professionally styled attendance report PDF with Turkish character support.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=2*cm, 
        leftMargin=2*cm, 
        topMargin=2*cm, 
        bottomMargin=2*cm
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Register Turkish fonts
    use_turkish_fonts = register_turkish_fonts()
    base_font = 'DejaVu' if use_turkish_fonts else 'Helvetica'
    bold_font = 'DejaVu-Bold' if use_turkish_fonts else 'Helvetica-Bold'
    
    # Title Style - E-Okul blue theme
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=22,
        spaceAfter=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#2d5989'),
        fontName=bold_font,
        leading=26
    )
    
    # Subtitle Style
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=5,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4a76a8'),
        fontName=bold_font
    )
    
    # Info Style
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        textColor=colors.HexColor('#334155'),
        fontName=base_font
    )
    
    # Header with school name
    elements.append(Paragraph(school_name, title_style))
    elements.append(Paragraph("Yoklama Listesi", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Separator line
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#2d5989'), spaceAfter=0.5*cm))
    
    # Info Section
    elements.append(Paragraph(f"<b>Sınıf:</b> {class_name}", info_style))
    elements.append(Paragraph(f"<b>Tarih:</b> {date_str}", info_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Table Data
    data = [['No', 'Ad Soyad', 'Durum']]
    
    status_map = {
        'present': 'Var',
        'absent': 'Yok',
        'late': 'Geç',
        'excused': 'İzinli',
        None: '-'
    }
    
    present_count = 0
    absent_count = 0
    late_count = 0
    excused_count = 0
    
    for student in students:
        status_key = student['attendance_status']
        status_text = status_map.get(status_key, '-')
        
        if status_key == 'present':
            present_count += 1
        elif status_key == 'absent':
            absent_count += 1
        elif status_key == 'late':
            late_count += 1
        elif status_key == 'excused':
            excused_count += 1
            
        data.append([
            str(student['student_no']),
            f"{student['first_name']} {student['last_name']}",
            status_text
        ])
        
    # Table Style - E-Okul themed
    table = Table(data, colWidths=[3*cm, 10*cm, 3*cm])
    table.setStyle(TableStyle([
        # Header styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2d5989')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), bold_font),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Body styling
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#334155')),
        ('FONTNAME', (0, 1), (-1, -1), base_font),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # No column center
        ('ALIGN', (1, 1), (1, -1), 'LEFT'),     # Name column left
        ('ALIGN', (2, 1), (2, -1), 'CENTER'),   # Status column center
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#1e4066')),
        
        # Alternating row colors
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    
    # Colorize Status Cells
    for i, row in enumerate(data[1:], start=1):
        status = row[2]
        if status == 'Yok':
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#dc2626')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
        elif status == 'Var':
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#16a34a')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
        elif status == 'Geç':
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#ea580c')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
        elif status == 'İzinli':
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#2563eb')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
            
    elements.append(table)
    
    # Summary Section
    elements.append(Spacer(1, 0.7*cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceAfter=0.3*cm))
    
    summary_style = ParagraphStyle(
        'Summary',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#334155'),
        fontName=base_font,
        leading=16
    )
    
    total_students = len(students)
    summary_html = f"""
    <b>Özet:</b><br/>
    Toplam Öğrenci: {total_students}<br/>
    <font color="#16a34a">Var: {present_count}</font> | 
    <font color="#dc2626">Yok: {absent_count}</font> | 
    <font color="#ea580c">Geç: {late_count}</font> | 
    <font color="#2563eb">İzinli: {excused_count}</font>
    """
    elements.append(Paragraph(summary_html, summary_style))
    
    # Footer
    elements.append(Spacer(1, 1*cm))
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#6b7280'),
        fontName=base_font
    )
    elements.append(Paragraph("OĞUZHAN TOPAL - E-Sınıf Yönetim Sistemi V2", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

def generate_class_success_pdf(class_name, students, school_name="E-SINIF V2"):
    """
    Generates a class success report PDF with students ranked by performance score.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=2*cm, 
        leftMargin=2*cm, 
        topMargin=2*cm, 
        bottomMargin=2*cm
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Register Turkish fonts
    use_turkish_fonts = register_turkish_fonts()
    base_font = 'DejaVu' if use_turkish_fonts else 'Helvetica'
    bold_font = 'DejaVu-Bold' if use_turkish_fonts else 'Helvetica-Bold'
    
    # Title Style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=22,
        spaceAfter=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#2d5989'),
        fontName=bold_font,
        leading=26
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=5,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4a76a8'),
        fontName=bold_font
    )
    
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        textColor=colors.HexColor('#334155'),
        fontName=base_font
    )
    
    # Header
    elements.append(Paragraph(school_name, title_style))
    elements.append(Paragraph("Sınıf Başarı Raporu", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Separator
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#2d5989'), spaceAfter=0.5*cm))
    
    # Info Section
    elements.append(Paragraph(f"<b>Sınıf:</b> {class_name}", info_style))
    elements.append(Paragraph(f"<b>Toplam Öğrenci:</b> {len(students)}", info_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Table Data
    data = [['Sıra', 'Öğrenci No', 'Ad Soyad', 'Performans Skoru']]
    
    for rank, student in enumerate(students, start=1):
        data.append([
            str(rank),
            str(student['student_no']),
            f"{student['first_name']} {student['last_name']}",
            f"{student['avg_score']:.2f}"
        ])
    
    # Table Style
    table = Table(data, colWidths=[2*cm, 3*cm, 8*cm, 3.5*cm])
    table.setStyle(TableStyle([
        # Header styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2d5989')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), bold_font),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Body styling
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#334155')),
        ('FONTNAME', (0, 1), (-1, -1), base_font),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # Rank column center
        ('ALIGN', (1, 1), (1, -1), 'CENTER'),  # Student No center
        ('ALIGN', (2, 1), (2, -1), 'LEFT'),    # Name left
        ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # Score center
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#1e4066')),
        
        # Alternating row colors
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    
    # Highlight top 3 students (green) and bottom 3 students (red)
    total_students = len(students)
    if total_students > 0:
        # Top 3 - Green highlight
        for i in range(1, min(4, total_students + 1)):
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, i), (-1, i), colors.HexColor('#dcfce7')),
                ('TEXTCOLOR', (0, i), (-1, i), colors.HexColor('#166534')),
                ('FONTNAME', (0, i), (-1, i), bold_font)
            ]))
        
        # Bottom 3 - Red highlight (only if more than 3 students)
        if total_students > 3:
            start_row = max(4, total_students - 2)
            for i in range(start_row, total_students + 1):
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fee2e2')),
                    ('TEXTCOLOR', (0, i), (-1, i), colors.HexColor('#991b1b')),
                    ('FONTNAME', (0, i), (-1, i), bold_font)
                ]))
    
    elements.append(table)
    
    # Legend
    elements.append(Spacer(1, 0.7*cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceAfter=0.3*cm))
    
    legend_style = ParagraphStyle(
        'Legend',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#6b7280'),
        fontName=base_font,
        leading=14
    )
    
    legend_html = """
    <b>Renk Açıklaması:</b><br/>
    <font color="#166534">■ Yeşil: En başarılı 3 öğrenci</font> | 
    <font color="#991b1b">■ Kırmızı: En az başarılı 3 öğrenci</font>
    """
    elements.append(Paragraph(legend_html, legend_style))
    
    # Footer
    elements.append(Spacer(1, 1*cm))
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#6b7280'),
        fontName=base_font
    )
    elements.append(Paragraph("OĞUZHAN TOPAL - E-Sınıf Yönetim Sistemi V2", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

def generate_evaluation_pdf(evaluation, records, school_name="E-SINIF V2"):
    """
    Generates a detailed evaluation report PDF.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=2*cm, 
        leftMargin=2*cm, 
        topMargin=2*cm, 
        bottomMargin=2*cm
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Register Turkish fonts
    use_turkish_fonts = register_turkish_fonts()
    base_font = 'DejaVu' if use_turkish_fonts else 'Helvetica'
    bold_font = 'DejaVu-Bold' if use_turkish_fonts else 'Helvetica-Bold'
    
    # Title Style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=22,
        spaceAfter=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#2d5989'),
        fontName=bold_font,
        leading=26
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=5,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4a76a8'),
        fontName=bold_font
    )
    
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        textColor=colors.HexColor('#334155'),
        fontName=base_font
    )
    
    # Header
    elements.append(Paragraph(school_name, title_style))
    elements.append(Paragraph("Değerlendirme Raporu", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Separator
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#2d5989'), spaceAfter=0.5*cm))
    
    # Info Section
    elements.append(Paragraph(f"<b>Değerlendirme Adı:</b> {evaluation['name']}", info_style))
    elements.append(Paragraph(f"<b>Sınıf:</b> {evaluation['class_name']}", info_style))
    elements.append(Paragraph(f"<b>Tür:</b> {evaluation['type_name']}", info_style))
    elements.append(Paragraph(f"<b>Tarih:</b> {evaluation['created_at']}", info_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Table Data
    data = [['Öğrenci No', 'Ad Soyad', 'Durum', 'Notlar']]
    
    status_map = {
        'plus': '+ (Olumlu)',
        'minus': '- (Olumsuz)',
        'none': 'Değerlendirilmedi'
    }
    
    plus_count = 0
    minus_count = 0
    none_count = 0
    
    for record in records:
        status = record['status']
        status_text = status_map.get(status, '-')
        
        if status == 'plus':
            plus_count += 1
        elif status == 'minus':
            minus_count += 1
        else:
            none_count += 1
            
        data.append([
            str(record['student_no']),
            f"{record['first_name']} {record['last_name']}",
            status_text,
            record['notes'] or '-'
        ])
    
    # Table Style
    table = Table(data, colWidths=[3*cm, 6*cm, 4*cm, 4*cm])
    table.setStyle(TableStyle([
        # Header styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2d5989')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), bold_font),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Body styling
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#334155')),
        ('FONTNAME', (0, 1), (-1, -1), base_font),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # No center
        ('ALIGN', (1, 1), (1, -1), 'LEFT'),    # Name left
        ('ALIGN', (2, 1), (2, -1), 'CENTER'),  # Status center
        ('ALIGN', (3, 1), (3, -1), 'LEFT'),    # Notes left
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#1e4066')),
        
        # Alternating row colors
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    
    # Colorize Status Cells
    for i, row in enumerate(data[1:], start=1):
        status_text = row[2]
        if 'Olumsuz' in status_text:
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#dc2626')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
        elif 'Olumlu' in status_text:
            table.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#16a34a')),
                ('FONTNAME', (2, i), (2, i), bold_font)
            ]))
            
    elements.append(table)
    
    # Summary Section
    elements.append(Spacer(1, 0.7*cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceAfter=0.3*cm))
    
    summary_style = ParagraphStyle(
        'Summary',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#334155'),
        fontName=base_font,
        leading=16
    )
    
    total_students = len(records)
    summary_html = f"""
    <b>Özet:</b><br/>
    Toplam Öğrenci: {total_students}<br/>
    <font color="#16a34a">Olumlu (+): {plus_count}</font> | 
    <font color="#dc2626">Olumsuz (-): {minus_count}</font> | 
    <font color="#6b7280">Değerlendirilmedi: {none_count}</font>
    """
    elements.append(Paragraph(summary_html, summary_style))
    
    # Footer
    elements.append(Spacer(1, 1*cm))
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#6b7280'),
        fontName=base_font
    )
    elements.append(Paragraph("OĞUZHAN TOPAL - E-Sınıf Yönetim Sistemi V2", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer
