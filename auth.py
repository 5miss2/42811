from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import User
from app import db
from functools import wraps

auth = Blueprint('auth', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('您没有权限访问此页面。', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def dispatcher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_dispatcher():
            flash('您没有权限访问此页面。', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误。', 'danger')
    
    return render_template('auth/login.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth.route('/users')
@login_required
@admin_required
def users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('auth/users.html', users=users)

@auth.route('/user/create', methods=['GET', 'POST'])
@login_required
@admin_required
def user_create():
    if request.method == 'POST':
        username = request.form.get('username')
        real_name = request.form.get('real_name')
        password = request.form.get('password')
        role = request.form.get('role')
        department = request.form.get('department')
        phone = request.form.get('phone')
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('用户名已存在。', 'danger')
            return redirect(url_for('auth.user_create'))
        
        user = User(
            username=username,
            real_name=real_name,
            role=role,
            department=department,
            phone=phone
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('用户创建成功。', 'success')
        return redirect(url_for('auth.users'))
    
    return render_template('auth/user_form.html', user=None, title='创建用户')

@auth.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def user_edit(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.real_name = request.form.get('real_name')
        user.role = request.form.get('role')
        user.department = request.form.get('department')
        user.phone = request.form.get('phone')
        
        password = request.form.get('password')
        if password:
            user.set_password(password)
        
        db.session.commit()
        flash('用户信息更新成功。', 'success')
        return redirect(url_for('auth.users'))
    
    return render_template('auth/user_form.html', user=user, title='编辑用户')

@auth.route('/user/<int:user_id>/toggle_active')
@login_required
@admin_required
def user_toggle_active(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('不能禁用自己的账户。', 'danger')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        status = '已禁用' if not user.is_active else '已启用'
        flash(f'用户{status}。', 'success')
    return redirect(url_for('auth.users'))

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.real_name = request.form.get('real_name')
        current_user.department = request.form.get('department')
        current_user.phone = request.form.get('phone')
        
        password = request.form.get('password')
        if password:
            current_user.set_password(password)
        
        db.session.commit()
        flash('个人信息更新成功。', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html', user=current_user)
