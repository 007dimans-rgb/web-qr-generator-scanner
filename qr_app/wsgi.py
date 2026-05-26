"""
WSGI конфігурація для PythonAnywhere
"""
import sys
import os

# Додаємо шлях до вашого проєкту
project_home = '/home/Xelldor/qr_app'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Активуємо віртуальне середовище
activate_this = '/home/Xelldor/.virtualenvs/qr_env/bin/activate_this.py'
if os.path.exists(activate_this):
    with open(activate_this) as f:
        exec(f.read(), {'__file__': activate_this})

# Імпортуємо Flask додаток
from app import create_app
from app.models import db

# Створюємо додаток
application = create_app('production')

# Ініціалізуємо базу даних
with application.app_context():
    db.create_all()