from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import Maintenance, Vehicle
from app import db
from auth import dispatcher_required
from datetime import datetime
from sqlalchemy import func

maintenance = Blueprint('maintenance', __name__)

def generate_maintenance_number():
    today = datetime.now().strftime('%Y%m%d')
    count = Maintenance.query.filter(
        Maintenance.record_number.like(f'WX{today}%')
    ).count()
    return f'WX{today}{count + 1:04d}'

@maintenance.route('/')
@login_required
def list():
    vehicle_filter = request.args.get('vehicle_id', '', type=int)
    maintenance_type_filter = request.args.get('maintenance_type', '')
    status_filter = request.args.get('status', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Maintenance.query
    
    if vehicle_filter:
        query = query.filter_by(vehicle_id=vehicle_filter)
    
    if maintenance_type_filter:
        query = query.filter_by(maintenance_type=maintenance_type_filter)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if start_date:
        query = query.filter(Maintenance.maintenance_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(Maintenance.maintenance_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    maintenance_records = query.order_by(Maintenance.created_at.desc()).all()
    vehicles = Vehicle.query.all()
    
    maintenance_types = db.session.query(Maintenance.maintenance_type).distinct().all()
    maintenance_types = [mt[0] for mt in maintenance_types]
    
    total_cost = db.session.query(func.sum(Maintenance.cost)).filter(
        Maintenance.id.in_([r.id for r in maintenance_records])
    ).scalar() or 0
    
    return render_template('maintenance/list.html',
                         records=maintenance_records,
                         vehicles=vehicles,
                         maintenance_types=maintenance_types,
                         vehicle_filter=vehicle_filter,
                         maintenance_type_filter=maintenance_type_filter,
                         status_filter=status_filter,
                         start_date=start_date,
                         end_date=end_date,
                         total_cost=total_cost)

@maintenance.route('/<int:record_id>')
@login_required
def detail(record_id):
    record = Maintenance.query.get_or_404(record_id)
    return render_template('maintenance/detail.html', record=record)

@maintenance.route('/create', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create():
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        maintenance_type = request.form.get('maintenance_type')
        description = request.form.get('description')
        maintenance_date = request.form.get('maintenance_date')
        odometer = request.form.get('odometer', type=float)
        cost = request.form.get('cost', type=float)
        service_provider = request.form.get('service_provider')
        status = request.form.get('status')
        next_maintenance_date = request.form.get('next_maintenance_date')
        next_maintenance_mileage = request.form.get('next_maintenance_mileage', type=float)
        remark = request.form.get('remark')
        
        record = Maintenance(
            record_number=generate_maintenance_number(),
            vehicle_id=vehicle_id,
            operator_id=current_user.id,
            maintenance_type=maintenance_type,
            description=description,
            maintenance_date=datetime.strptime(maintenance_date, '%Y-%m-%d').date() if maintenance_date else datetime.now().date(),
            odometer=odometer,
            cost=cost,
            service_provider=service_provider,
            status=status,
            next_maintenance_date=datetime.strptime(next_maintenance_date, '%Y-%m-%d').date() if next_maintenance_date else None,
            next_maintenance_mileage=next_maintenance_mileage,
            remark=remark
        )
        
        if odometer:
            vehicle = Vehicle.query.get(vehicle_id)
            vehicle.current_mileage = odometer
        
        db.session.add(record)
        db.session.commit()
        
        flash('维修保养记录创建成功。', 'success')
        return redirect(url_for('maintenance.list'))
    
    vehicles = Vehicle.query.all()
    return render_template('maintenance/form.html', record=None, vehicles=vehicles, title='添加维修保养记录')

@maintenance.route('/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def edit(record_id):
    record = Maintenance.query.get_or_404(record_id)
    
    if request.method == 'POST':
        record.vehicle_id = request.form.get('vehicle_id', type=int)
        record.maintenance_type = request.form.get('maintenance_type')
        record.description = request.form.get('description')
        
        maintenance_date = request.form.get('maintenance_date')
        record.maintenance_date = datetime.strptime(maintenance_date, '%Y-%m-%d').date() if maintenance_date else record.maintenance_date
        
        record.odometer = request.form.get('odometer', type=float)
        record.cost = request.form.get('cost', type=float)
        record.service_provider = request.form.get('service_provider')
        record.status = request.form.get('status')
        
        next_maintenance_date = request.form.get('next_maintenance_date')
        record.next_maintenance_date = datetime.strptime(next_maintenance_date, '%Y-%m-%d').date() if next_maintenance_date else None
        
        record.next_maintenance_mileage = request.form.get('next_maintenance_mileage', type=float)
        record.remark = request.form.get('remark')
        
        db.session.commit()
        flash('维修保养记录更新成功。', 'success')
        return redirect(url_for('maintenance.detail', record_id=record.id))
    
    vehicles = Vehicle.query.all()
    return render_template('maintenance/form.html', record=record, vehicles=vehicles, title='编辑维修保养记录')

@maintenance.route('/reminders')
@login_required
@dispatcher_required
def reminders():
    today = datetime.now().date()
    
    upcoming_maintenance = Maintenance.query.filter(
        Maintenance.next_maintenance_date >= today,
        Maintenance.next_maintenance_date <= today.replace(day=today.day + 30)
    ).order_by(Maintenance.next_maintenance_date).all()
    
    vehicles = Vehicle.query.all()
    
    return render_template('maintenance/reminders.html',
                         upcoming_maintenance=upcoming_maintenance,
                         vehicles=vehicles)
