from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import Dispatch, Application, Vehicle, DrivingRecord
from app import db
from auth import dispatcher_required
from datetime import datetime

dispatches = Blueprint('dispatches', __name__)

def generate_dispatch_number():
    today = datetime.now().strftime('%Y%m%d')
    count = Dispatch.query.filter(
        Dispatch.dispatch_number.like(f'DD{today}%')
    ).count()
    return f'DD{today}{count + 1:04d}'

@dispatches.route('/')
@login_required
@dispatcher_required
def list():
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')
    
    query = Dispatch.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if search:
        query = query.filter(
            Dispatch.dispatch_number.contains(search) |
            Dispatch.driver_name.contains(search)
        )
    
    dispatches_list = query.order_by(Dispatch.created_at.desc()).all()
    
    return render_template('dispatches/list.html',
                         dispatches=dispatches_list,
                         status_filter=status_filter,
                         search=search)

@dispatches.route('/<int:dispatch_id>')
@login_required
@dispatcher_required
def detail(dispatch_id):
    dispatch = Dispatch.query.get_or_404(dispatch_id)
    return render_template('dispatches/detail.html', dispatch=dispatch)

@dispatches.route('/create/<int:application_id>', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create(application_id):
    application = Application.query.get_or_404(application_id)
    
    if application.status not in ['approved']:
        flash('只有已批准的申请才能派车。', 'danger')
        return redirect(url_for('applications.detail', application_id=application.id))
    
    available_vehicles = Vehicle.query.filter_by(status='available').all()
    
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        driver_name = request.form.get('driver_name')
        driver_phone = request.form.get('driver_phone')
        departure_mileage = request.form.get('departure_mileage', type=float)
        remark = request.form.get('remark')
        
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle or vehicle.status != 'available':
            flash('所选车辆不可用。', 'danger')
            return redirect(url_for('dispatches.create', application_id=application.id))
        
        dispatch = Dispatch(
            dispatch_number=generate_dispatch_number(),
            application_id=application.id,
            vehicle_id=vehicle_id,
            dispatcher_id=current_user.id,
            driver_name=driver_name,
            driver_phone=driver_phone,
            departure_mileage=departure_mileage,
            remark=remark,
            status='dispatched'
        )
        
        vehicle.status = 'in_use'
        application.status = 'dispatched'
        
        db.session.add(dispatch)
        db.session.commit()
        
        flash('派车成功。', 'success')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    return render_template('dispatches/form.html',
                         dispatch=None,
                         application=application,
                         available_vehicles=available_vehicles,
                         title='调度派车')

@dispatches.route('/<int:dispatch_id>/complete', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def complete(dispatch_id):
    dispatch = Dispatch.query.get_or_404(dispatch_id)
    
    if dispatch.status not in ['dispatched', 'in_progress']:
        flash('此调度状态不允许完成。', 'danger')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    if request.method == 'POST':
        return_mileage = request.form.get('return_mileage', type=float)
        end_time = request.form.get('end_time')
        remark = request.form.get('remark')
        
        dispatch.return_mileage = return_mileage
        dispatch.end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M') if end_time else datetime.utcnow()
        dispatch.status = 'completed'
        dispatch.remark = (dispatch.remark or '') + f'\n{remark}' if remark else dispatch.remark
        
        vehicle = dispatch.vehicle
        vehicle.status = 'available'
        if return_mileage:
            vehicle.current_mileage = return_mileage
        
        application = dispatch.application
        application.status = 'completed'
        
        if return_mileage and dispatch.departure_mileage:
            driving_record = DrivingRecord(
                record_number=f'JL{datetime.now().strftime("%Y%m%d%H%M%S")}',
                dispatch_id=dispatch.id,
                vehicle_id=dispatch.vehicle_id,
                driver_name=dispatch.driver_name,
                departure_place=dispatch.application.departure_place,
                destination=dispatch.application.destination,
                departure_time=dispatch.start_time or dispatch.dispatch_time,
                arrival_time=dispatch.end_time,
                departure_mileage=dispatch.departure_mileage,
                arrival_mileage=return_mileage,
                mileage=return_mileage - dispatch.departure_mileage,
                purpose=dispatch.application.purpose
            )
            db.session.add(driving_record)
        
        db.session.commit()
        flash('派车任务已完成。', 'success')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    return render_template('dispatches/complete.html', dispatch=dispatch)

@dispatches.route('/<int:dispatch_id>/start')
@login_required
@dispatcher_required
def start(dispatch_id):
    dispatch = Dispatch.query.get_or_404(dispatch_id)
    
    if dispatch.status != 'dispatched':
        flash('此调度状态不允许开始。', 'danger')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    dispatch.status = 'in_progress'
    dispatch.start_time = datetime.utcnow()
    db.session.commit()
    
    flash('派车任务已开始。', 'success')
    return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
