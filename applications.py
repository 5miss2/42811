from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import Application, Vehicle
from app import db
from auth import dispatcher_required
from datetime import datetime

applications = Blueprint('applications', __name__)

def generate_application_number():
    today = datetime.now().strftime('%Y%m%d')
    count = Application.query.filter(
        Application.application_number.like(f'SQ{today}%')
    ).count()
    return f'SQ{today}{count + 1:04d}'

@applications.route('/')
@login_required
def list():
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')
    
    query = Application.query
    
    if not current_user.is_dispatcher():
        query = query.filter_by(applicant_id=current_user.id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if search:
        query = query.filter(
            Application.application_number.contains(search) |
            Application.purpose.contains(search)
        )
    
    applications_list = query.order_by(Application.created_at.desc()).all()
    
    return render_template('applications/list.html',
                         applications=applications_list,
                         status_filter=status_filter,
                         search=search)

@applications.route('/<int:application_id>')
@login_required
def detail(application_id):
    application = Application.query.get_or_404(application_id)
    
    if not current_user.is_dispatcher() and application.applicant_id != current_user.id:
        flash('您没有权限查看此申请。', 'danger')
        return redirect(url_for('applications.list'))
    
    return render_template('applications/detail.html', application=application)

@applications.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        purpose = request.form.get('purpose')
        departure_place = request.form.get('departure_place')
        destination = request.form.get('destination')
        departure_time = request.form.get('departure_time')
        return_time = request.form.get('return_time')
        passenger_count = request.form.get('passenger_count', 1, type=int)
        passengers = request.form.get('passengers')
        remark = request.form.get('remark')
        
        application = Application(
            application_number=generate_application_number(),
            applicant_id=current_user.id,
            purpose=purpose,
            departure_place=departure_place,
            destination=destination,
            departure_time=datetime.strptime(departure_time, '%Y-%m-%dT%H:%M') if departure_time else None,
            return_time=datetime.strptime(return_time, '%Y-%m-%dT%H:%M') if return_time else None,
            passenger_count=passenger_count,
            passengers=passengers,
            remark=remark
        )
        
        db.session.add(application)
        db.session.commit()
        
        flash('用车申请已提交。', 'success')
        return redirect(url_for('applications.list'))
    
    return render_template('applications/form.html', application=None, title='申请用车')

@applications.route('/<int:application_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(application_id):
    application = Application.query.get_or_404(application_id)
    
    if application.applicant_id != current_user.id and not current_user.is_dispatcher():
        flash('您没有权限编辑此申请。', 'danger')
        return redirect(url_for('applications.list'))
    
    if application.status not in ['pending', 'rejected']:
        flash('此申请已处理，无法编辑。', 'danger')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    if request.method == 'POST':
        application.purpose = request.form.get('purpose')
        application.departure_place = request.form.get('departure_place')
        application.destination = request.form.get('destination')
        
        departure_time = request.form.get('departure_time')
        application.departure_time = datetime.strptime(departure_time, '%Y-%m-%dT%H:%M') if departure_time else None
        
        return_time = request.form.get('return_time')
        application.return_time = datetime.strptime(return_time, '%Y-%m-%dT%H:%M') if return_time else None
        
        application.passenger_count = request.form.get('passenger_count', 1, type=int)
        application.passengers = request.form.get('passengers')
        application.remark = request.form.get('remark')
        application.status = 'pending'
        
        db.session.commit()
        flash('用车申请已更新。', 'success')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    return render_template('applications/form.html', application=application, title='编辑申请')

@applications.route('/<int:application_id>/cancel')
@login_required
def cancel(application_id):
    application = Application.query.get_or_404(application_id)
    
    if application.applicant_id != current_user.id and not current_user.is_dispatcher():
        flash('您没有权限取消此申请。', 'danger')
        return redirect(url_for('applications.list'))
    
    if application.status not in ['pending']:
        flash('此申请已处理，无法取消。', 'danger')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    application.status = 'cancelled'
    db.session.commit()
    flash('用车申请已取消。', 'success')
    return redirect(url_for('applications.list'))

@applications.route('/<int:application_id>/approve')
@login_required
@dispatcher_required
def approve(application_id):
    application = Application.query.get_or_404(application_id)
    
    if application.status != 'pending':
        flash('此申请状态不允许审批。', 'danger')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    application.status = 'approved'
    db.session.commit()
    flash('用车申请已批准。', 'success')
    return redirect(url_for('applications.detail', application_id=application.id))

@applications.route('/<int:application_id>/reject', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def reject(application_id):
    application = Application.query.get_or_404(application_id)
    
    if application.status != 'pending':
        flash('此申请状态不允许驳回。', 'danger')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    if request.method == 'POST':
        reject_reason = request.form.get('reject_reason', '')
        application.status = 'rejected'
        application.remark = (application.remark or '') + f'\n驳回原因：{reject_reason}'
        db.session.commit()
        flash('用车申请已驳回。', 'success')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    return render_template('applications/reject.html', application=application)
