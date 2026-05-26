"""
Конфігураційний файл для різних середовищ
"""
import os
from datetime import timedelta

class Config:
    """Базові налаштування для всіх середовищ"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-this-in-production'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'app/static/uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 МБ максимальний розмір файлу
    
    # Налаштування сесій
    SESSION_PERMANENT = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)  # Сесія живе 7 днів
    REMEMBER_COOKIE_DURATION = timedelta(days=30)   # "Запам'ятати мене" на 30 днів

class DevelopmentConfig(Config):
    """Налаштування для розробки"""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(os.path.dirname(__file__), 'instance/qr_app.db')
    SQLALCHEMY_ECHO = False  # Якщо True - показує всі SQL-запити в консолі

class TestingConfig(Config):
    """Налаштування для тестування"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # База в пам'яті
    WTF_CSRF_ENABLED = False

class ProductionConfig(Config):
    """Налаштування для продакшну"""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(os.path.dirname(__file__), 'instance/qr_app.db')

# Словник конфігурацій для вибору
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}