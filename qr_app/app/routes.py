from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import login_required, current_user
from app import db
from app.models import QRCode, ScanHistory
from datetime import datetime
import csv
import io
import base64
import qrcode
from PIL import Image
import re

bp = Blueprint('main', __name__)

@bp.route('/', methods=['GET'])
@login_required
def index():
    return render_template('index.html')

@bp.route('/generate-page', methods=['GET'])
@login_required
def generate_page():
    return render_template('generate.html')

@bp.route('/scan-page', methods=['GET'])
@login_required
def scan_page():
    return render_template('scan.html')

@bp.route('/history-page', methods=['GET'])
@login_required
def history_page():
    return render_template('history.html')

@bp.route('/api/generate', methods=['POST'])
@login_required
def api_generate():
    data_type = request.form.get('data_type', 'text')
    content = request.form.get('content', '')
    size = int(request.form.get('size', 300))
    color = request.form.get('color', '#000000')
    
    if data_type == 'wifi':
        ssid = request.form.get('ssid', '')
        password = request.form.get('password', '')
        encryption = request.form.get('encryption', 'WPA')
        content = f'WIFI:S:{ssid};T:{encryption};P:{password};;'
    elif data_type == 'contact':
        name = request.form.get('name', '')
        phone = request.form.get('phone', '')
        email = request.form.get('email', '')
        content = f'BEGIN:VCARD\nVERSION:3.0\nFN:{name}\nTEL:{phone}\nEMAIL:{email}\nEND:VCARD'
    elif data_type == 'url':
        if not content:
            return jsonify({'error': 'Введіть URL'}), 400
        if not content.startswith(('http://', 'https://')):
            content = 'https://' + content
    
    if not content:
        return jsonify({'error': 'Введіть дані'}), 400
    
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(content)
        qr.make(fit=True)
        img = qr.make_image(fill_color=color, back_color="white")
        img = img.resize((size, size), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        qr_image = f'data:image/png;base64,{img_str}'
        
        qr_record = QRCode(
            data_type=data_type,
            content=content[:500],
            settings=f'{{"size":{size},"color":"{color}"}}',
            user_id=current_user.id
        )
        db.session.add(qr_record)
        db.session.commit()
        
        return jsonify({'success': True, 'qr_image': qr_image})
    except Exception as e:
        return jsonify({'error': f'Помилка: {str(e)}'}), 500

@bp.route('/api/scan/save', methods=['POST'])
@login_required
def api_scan_save():
    try:
        data = request.get_json()
        decoded_text = data.get('data', '')[:500]
        qr_type = data.get('type', 'Невідомо')
        source = data.get('source', 'unknown')
        
        scan_record = ScanHistory(
            decoded_text=decoded_text,
            qr_type=qr_type,
            scan_source=source,
            status='success',
            user_id=current_user.id
        )
        db.session.add(scan_record)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/api/history', methods=['GET'])
@login_required
def api_get_history():
    filter_type = request.args.get('type', 'all')
    items = []
    
    if filter_type in ['all', 'scans']:
        scans = ScanHistory.query.filter_by(user_id=current_user.id).order_by(ScanHistory.scanned_at.desc()).all()
        for s in scans:
            items.append({
                'id': s.id,
                'type': 'scan',
                'data': s.decoded_text[:100] if s.decoded_text else '',
                'qr_type': s.qr_type or 'Невідомо',
                'created_at': s.scanned_at.strftime('%Y-%m-%d %H:%M:%S')
            })
    
    if filter_type in ['all', 'generations']:
        generations = QRCode.query.filter_by(user_id=current_user.id).order_by(QRCode.created_at.desc()).all()
        for g in generations:
            items.append({
                'id': g.id,
                'type': 'generate',
                'content': g.content[:100] if g.content else '',
                'data_type': g.data_type,
                'created_at': g.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
    
    items.sort(key=lambda x: x['created_at'], reverse=True)
    return jsonify({'items': items, 'total': len(items)})

@bp.route('/api/history/clear', methods=['DELETE'])
@login_required
def api_clear_history():
    ScanHistory.query.filter_by(user_id=current_user.id).delete()
    QRCode.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify({'success': True})

@bp.route('/api/export/csv', methods=['GET'])
@login_required
def api_export_csv():
    scans = ScanHistory.query.filter_by(user_id=current_user.id).all()
    generations = QRCode.query.filter_by(user_id=current_user.id).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Тип', 'Дані', 'Тип даних', 'Дата'])
    for s in scans:
        writer.writerow([s.id, 'Сканування', s.decoded_text[:200], s.qr_type, s.scanned_at.strftime('%Y-%m-%d %H:%M:%S')])
    for g in generations:
        writer.writerow([g.id, 'Генерація', g.content[:200], g.data_type, g.created_at.strftime('%Y-%m-%d %H:%M:%S')])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')), mimetype='text/csv', as_attachment=True, download_name='qr_history.csv')

@bp.route('/api/export/pdf', methods=['GET'])
@login_required
def api_export_pdf():
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        import tempfile
        
        scans = ScanHistory.query.filter_by(user_id=current_user.id).all()
        generations = QRCode.query.filter_by(user_id=current_user.id).all()
        
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        temp_file.close()
        
        doc = SimpleDocTemplate(temp_file.name, pagesize=landscape(A4), topMargin=20*mm, bottomMargin=20*mm)
        styles = getSampleStyleSheet()
        
        elements = []
        elements.append(Paragraph(f"Історія користувача {current_user.username}", styles['Title']))
        elements.append(Spacer(1, 10*mm))
        
        table_data = [['ID', 'Тип', 'Дані', 'Дата']]
        for s in scans:
            table_data.append([str(s.id), 'Сканування', s.decoded_text[:80], s.scanned_at.strftime('%Y-%m-%d %H:%M:%S')])
        for g in generations:
            table_data.append([str(g.id), 'Генерація', g.content[:80], g.created_at.strftime('%Y-%m-%d %H:%M:%S')])
        
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(table)
        
        doc.build(elements)
        return send_file(temp_file.name, mimetype='application/pdf', as_attachment=True, download_name=f'history_{current_user.username}.pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
