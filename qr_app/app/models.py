"""
Моделі бази даних для QR-додатку
"""
from app import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import json

class User(UserMixin, db.Model):
    """Модель користувача для автентифікації"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Зв'язки з іншими таблицями
    qrcodes = db.relationship('QRCode', backref='author', lazy=True, cascade='all, delete-orphan')
    scans = db.relationship('ScanHistory', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Хешування пароля перед збереженням"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Перевірка пароля при вході"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class QRCode(db.Model):
    """Модель для збереження згенерованих QR-кодів"""
    __tablename__ = 'qrcodes'
    
    id = db.Column(db.Integer, primary_key=True)
    data_type = db.Column(db.String(50), nullable=False)   # text, url, wifi, contact
    content = db.Column(db.Text, nullable=False)            # Вміст, що кодується
    settings = db.Column(db.Text, default='{}')             # JSON з параметрами
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Зовнішній ключ до користувача
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    def get_settings_dict(self):
        """Повертає налаштування у вигляді словника Python"""
        return json.loads(self.settings) if self.settings else {}
    
    def set_settings_dict(self, settings_dict):
        """Зберігає налаштування зі словника у JSON"""
        self.settings = json.dumps(settings_dict)
    
    def __repr__(self):
        return f'<QRCode {self.id}: {self.data_type}>'


class ScanHistory(db.Model):
    """Модель для збереження історії сканувань QR-кодів"""
    __tablename__ = 'scan_history'
    
    id = db.Column(db.Integer, primary_key=True)
    decoded_text = db.Column(db.Text, nullable=False)       # Розпізнаний текст
    qr_type = db.Column(db.String(50))                      # URL, текст, контакт, Wi-Fi
    scan_source = db.Column(db.String(20), default='file')  # 'camera' або 'file'
    status = db.Column(db.String(20), default='success')    # 'success', 'failed'
    error_message = db.Column(db.Text, default='')          # Повідомлення про помилку
    scanned_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Зовнішній ключ до користувача
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    def __repr__(self):
        return f'<ScanHistory {self.id}: {self.decoded_text[:50]}>'