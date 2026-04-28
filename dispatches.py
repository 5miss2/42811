from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from models import Dispatch, Application, Vehicle, DrivingRecord, User
from app import db
from auth import dispatcher_required
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_, case

dispatches = Blueprint('dispatches', __name__)

def generate_dispatch_number():
    today = datetime.now().strftime('%Y%m%d')
    count = Dispatch.query.filter(
        Dispatch.dispatch_number.like(f'DD{today}%')
    ).count()
    return f'DD{today}{count + 1:04d}'

def check_vehicle_availability(vehicle_id, start_time, end_time, exclude_dispatch_id=None):
    if not start_time or not end_time:
        return True, []
    
    query = Dispatch.query.filter(
        Dispatch.vehicle_id == vehicle_id,
        Dispatch.status.in_(['dispatched', 'in_progress'])
    )
    
    if exclude_dispatch_id:
        query = query.filter(Dispatch.id != exclude_dispatch_id)
    
    conflicts = []
    for dispatch in query.all():
        app = dispatch.application
        if app:
            app_start = app.departure_time or dispatch.dispatch_time
            app_end = app.return_time or dispatch.dispatch_time + timedelta(hours=4)
            
            if (start_time < app_end and end_time > app_start):
                conflicts.append({
                    'dispatch_number': dispatch.dispatch_number,
                    'start_time': app_start.strftime('%Y-%m-%d %H:%M') if app_start else '未知',
                    'end_time': app_end.strftime('%Y-%m-%d %H:%M') if app_end else '未知'
                })
    
    return len(conflicts) == 0, conflicts

def get_recommended_vehicles(application):
    available_vehicles = Vehicle.query.filter_by(status='available').all()
    
    if not application or not application.departure_time or not application.return_time:
        return available_vehicles, []
    
    recommended = []
    conflicts_info = []
    
    for vehicle in available_vehicles:
        is_available, conflicts = check_vehicle_availability(
            vehicle.id,
            application.departure_time,
            application.return_time
        )
        
        if is_available:
            recommended.append(vehicle)
        else:
            conflicts_info.append({
                'vehicle': vehicle,
                'conflicts': conflicts
            })
    
    return recommended, conflicts_info

@dispatches.route('/')
@login_required
@dispatcher_required
def list():
    status_filter = request.args.get('status', '')
    vehicle_filter = request.args.get('vehicle_id', '', type=int)
    driver_filter = request.args.get('driver_name', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search = request.args.get('search', '')
    
    query = Dispatch.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if vehicle_filter:
        query = query.filter_by(vehicle_id=vehicle_filter)
    
    if driver_filter:
        query = query.filter(Dispatch.driver_name.contains(driver_filter))
    
    if start_date:
        query = query.filter(func.date(Dispatch.dispatch_time) >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(func.date(Dispatch.dispatch_time) <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if search:
        query = query.filter(
            Dispatch.dispatch_number.contains(search) |
            Dispatch.driver_name.contains(search)
        )
    
    dispatches_list = query.order_by(Dispatch.created_at.desc()).all()
    
    vehicles = Vehicle.query.all()
    
    total_count = Dispatch.query.count()
    dispatched_count = Dispatch.query.filter_by(status='dispatched').count()
    in_progress_count = Dispatch.query.filter_by(status='in_progress').count()
    completed_count = Dispatch.query.filter_by(status='completed').count()
    
    return render_template('dispatches/list.html',
                         dispatches=dispatches_list,
                         vehicles=vehicles,
                         status_filter=status_filter,
                         vehicle_filter=vehicle_filter,
                         driver_filter=driver_filter,
                         start_date=start_date,
                         end_date=end_date,
                         search=search,
                         total_count=total_count,
                         dispatched_count=dispatched_count,
                         in_progress_count=in_progress_count,
                         completed_count=completed_count)

@dispatches.route('/pending')
@login_required
@dispatcher_required
def pending():
    applications = Application.query.filter_by(status='approved').order_by(
        Application.created_at.desc()
    ).all()
    
    total_pending = len(applications)
    today = datetime.now().date()
    urgent_count = 0
    for app in applications:
        if app.departure_time and app.departure_time.date() <= today + timedelta(days=1):
            urgent_count += 1
            app.is_urgent = True
        else:
            app.is_urgent = False
    
    return render_template('dispatches/pending.html',
                         applications=applications,
                         total_pending=total_pending,
                         urgent_count=urgent_count,
                         datetime=datetime,
                         timedelta=timedelta)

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
    
    recommended_vehicles, conflicts_info = get_recommended_vehicles(application)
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
        
        is_available, conflicts = check_vehicle_availability(
            vehicle_id,
            application.departure_time,
            application.return_time
        )
        
        if not is_available:
            conflict_str = '; '.join([f"{c['dispatch_number']} ({c['start_time']} - {c['end_time']})" for c in conflicts])
            flash(f'车辆在该时间段已有派车任务冲突：{conflict_str}', 'danger')
            return redirect(url_for('dispatches.create', application_id=application.id))
        
        if not departure_mileage or departure_mileage <= 0:
            departure_mileage = vehicle.current_mileage
        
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
                         recommended_vehicles=recommended_vehicles,
                         conflicts_info=conflicts_info,
                         title='调度派车')

@dispatches.route('/<int:dispatch_id>/edit', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def edit(dispatch_id):
    dispatch = Dispatch.query.get_or_404(dispatch_id)
    
    if dispatch.status not in ['dispatched']:
        flash('只有已派车状态的调度可以编辑。', 'danger')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    available_vehicles = Vehicle.query.filter(
        or_(Vehicle.status == 'available', Vehicle.id == dispatch.vehicle_id)
    ).all()
    
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        driver_name = request.form.get('driver_name')
        driver_phone = request.form.get('driver_phone')
        departure_mileage = request.form.get('departure_mileage', type=float)
        remark = request.form.get('remark')
        
        new_vehicle = Vehicle.query.get(vehicle_id)
        if not new_vehicle:
            flash('所选车辆不存在。', 'danger')
            return redirect(url_for('dispatches.edit', dispatch_id=dispatch.id))
        
        if vehicle_id != dispatch.vehicle_id:
            if new_vehicle.status != 'available':
                flash('所选车辆不可用。', 'danger')
                return redirect(url_for('dispatches.edit', dispatch_id=dispatch.id))
            
            is_available, conflicts = check_vehicle_availability(
                vehicle_id,
                dispatch.application.departure_time,
                dispatch.application.return_time,
                exclude_dispatch_id=dispatch.id
            )
            
            if not is_available:
                conflict_str = '; '.join([f"{c['dispatch_number']} ({c['start_time']} - {c['end_time']})" for c in conflicts])
                flash(f'车辆在该时间段已有派车任务冲突：{conflict_str}', 'danger')
                return redirect(url_for('dispatches.edit', dispatch_id=dispatch.id))
            
            old_vehicle = dispatch.vehicle
            old_vehicle.status = 'available'
            new_vehicle.status = 'in_use'
        
        dispatch.vehicle_id = vehicle_id
        dispatch.driver_name = driver_name
        dispatch.driver_phone = driver_phone
        if departure_mileage and departure_mileage > 0:
            dispatch.departure_mileage = departure_mileage
        dispatch.remark = remark
        
        db.session.commit()
        flash('调度信息已更新。', 'success')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    return render_template('dispatches/edit_form.html',
                         dispatch=dispatch,
                         available_vehicles=available_vehicles,
                         title='编辑调度')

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
        
        if return_mileage is None or return_mileage <= 0:
            flash('请输入有效的返回里程。', 'danger')
            return redirect(url_for('dispatches.complete', dispatch_id=dispatch.id))
        
        if dispatch.departure_mileage and return_mileage < dispatch.departure_mileage:
            flash('返回里程不能小于出发里程。', 'danger')
            return redirect(url_for('dispatches.complete', dispatch_id=dispatch.id))
        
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

@dispatches.route('/<int:dispatch_id>/cancel')
@login_required
@dispatcher_required
def cancel(dispatch_id):
    dispatch = Dispatch.query.get_or_404(dispatch_id)
    
    if dispatch.status not in ['dispatched']:
        flash('只有已派车状态的调度可以取消。', 'danger')
        return redirect(url_for('dispatches.detail', dispatch_id=dispatch.id))
    
    vehicle = dispatch.vehicle
    vehicle.status = 'available'
    
    application = dispatch.application
    application.status = 'approved'
    
    dispatch.status = 'cancelled'
    db.session.commit()
    
    flash('调度已取消，车辆已释放。', 'success')
    return redirect(url_for('dispatches.list'))

@dispatches.route('/statistics')
@login_required
@dispatcher_required
def statistics():
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', '', type=int)
    
    query = db.session.query(
        func.strftime('%Y-%m', Dispatch.dispatch_time).label('month'),
        func.count(Dispatch.id).label('total_count'),
        func.sum(
            case([(Dispatch.status == 'completed', Dispatch.return_mileage - Dispatch.departure_mileage)], else_=0)
        ).label('total_mileage')
    ).filter(
        func.strftime('%Y', Dispatch.dispatch_time) == str(year)
    )
    
    if month:
        query = query.filter(
            func.strftime('%m', Dispatch.dispatch_time) == f'{month:02d}'
        )
    
    monthly_stats = query.group_by(func.strftime('%Y-%m', Dispatch.dispatch_time)).all()
    
    vehicle_stats = db.session.query(
        Vehicle.plate_number,
        Vehicle.brand,
        Vehicle.model,
        func.count(Dispatch.id).label('dispatch_count'),
        func.sum(
            case([(Dispatch.status == 'completed', Dispatch.return_mileage - Dispatch.departure_mileage)], else_=0)
        ).label('total_mileage')
    ).outerjoin(Dispatch).filter(
        func.strftime('%Y', Dispatch.dispatch_time) == str(year)
    ).group_by(Vehicle.id).all()
    
    dispatcher_stats = db.session.query(
        User.real_name,
        func.count(Dispatch.id).label('dispatch_count')
    ).join(Dispatch, Dispatch.dispatcher_id == User.id).filter(
        func.strftime('%Y', Dispatch.dispatch_time) == str(year)
    ).group_by(User.id).all()
    
    years = db.session.query(
        func.strftime('%Y', Dispatch.dispatch_time).label('year')
    ).distinct().order_by('year').all()
    years = [int(y[0]) for y in years] if years else [datetime.now().year]
    
    return render_template('dispatches/statistics.html',
                         monthly_stats=monthly_stats,
                         vehicle_stats=vehicle_stats,
                         dispatcher_stats=dispatcher_stats,
                         years=years,
                         year=year,
                         month=month)
