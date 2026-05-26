from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User
import re

bp = Blueprint('auth', __name__, url_prefix='/auth')

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_username(username):
    pattern = r'^[a-zA-Z0-9_]{3,20}$'
    return re.match(pattern, username) is not None


@bp.route('/login-page', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        return redirect(url_for('auth.login_page'))
    return render_template('login.html')


@bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Дані не надано'}), 400
    
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not username or not email or not password:
        return jsonify({'error': 'Всі поля обов\'язкові'}), 400
    
    if not validate_username(username):
        return jsonify({'error': 'Ім\'я має містити 3-20 символів (літери, цифри, _)'}), 400
    
    if not validate_email(email):
        return jsonify({'error': 'Невірний формат email'}), 400
    
    if len(password) < 4:
        return jsonify({'error': 'Пароль має бути не менше 4 символів'}), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Користувач з таким іменем вже існує'}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Користувач з таким email вже існує'}), 400
    
    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    login_user(user, remember=True)
    
    return jsonify({'success': True, 'message': 'Реєстрація успішна', 'user': {'id': user.id, 'username': user.username, 'email': user.email}}), 201


@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Дані не надано'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': 'Введіть ім\'я та пароль'}), 400
    
    user = User.query.filter((User.username == username) | (User.email == username.lower())).first()
    
    if user and user.check_password(password):
        login_user(user, remember=data.get('remember', False))
        return jsonify({'success': True, 'message': 'Вхід виконано', 'user': {'id': user.id, 'username': user.username, 'email': user.email}})
    else:
        return jsonify({'error': 'Невірне ім\'я або пароль'}), 401


@bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'success': True, 'message': 'Вихід виконано'})


@bp.route('/status', methods=['GET'])
def auth_status():
    if current_user.is_authenticated:
        return jsonify({'authenticated': True, 'user': {'id': current_user.id, 'username': current_user.username, 'email': current_user.email}})
    else:
        return jsonify({'authenticated': False})
