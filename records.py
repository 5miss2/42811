from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import DrivingRecord, Vehicle
from app import db
from auth import dispatcher_required
from datetime import datetime

records = Blueprint('records', __name__)

def generate_record_number():
    today = datetime.now().strftime('%Y%m%d')
    count = DrivingRecord.query.filter(
        DrivingRecord.record_number.like(f'JL{today}%')
    ).count()
    return f'JL{today}{count + 1:04d}'

@records.route('/')
@login_required
def list():
    vehicle_filter = request.args.get('vehicle_id', '', type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search = request.args.get('search', '')
    
    query = DrivingRecord.query
    
    if vehicle_filter:
        query = query.filter_by(vehicle_id=vehicle_filter)
    
    if start_date:
        query = query.filter(DrivingRecord.departure_time >= datetime.strptime(start_date, '%Y-%m-%d'))
    
    if end_date:
        query = query.filter(DrivingRecord.departure_time <= datetime.strptime(end_date, '%Y-%m-%d'))
    
    if search:
        query = query.filter(
            DrivingRecord.record_number.contains(search) |
            DrivingRecord.driver_name.contains(search) |
            DrivingRecord.destination.contains(search)
        )
    
    records_list = query.order_by(DrivingRecord.created_at.desc()).all()
    vehicles = Vehicle.query.all()
    
    return render_template('records/list.html',
                         records=records_list,
                         vehicles=vehicles,
                         vehicle_filter=vehicle_filter,
                         start_date=start_date,
                         end_date=end_date,
                         search=search)

@records.route('/<int:record_id>')
@login_required
def detail(record_id):
    record = DrivingRecord.query.get_or_404(record_id)
    return render_template('records/detail.html', record=record)

@records.route('/create', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create():
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        driver_name = request.form.get('driver_name')
        departure_place = request.form.get('departure_place')
        destination = request.form.get('destination')
        departure_time = request.form.get('departure_time')
        arrival_time = request.form.get('arrival_time')
        departure_mileage = request.form.get('departure_mileage', type=float)
        arrival_mileage = request.form.get('arrival_mileage', type=float)
        purpose = request.form.get('purpose')
        remark = request.form.get('remark')
        
        mileage = 0
        if arrival_mileage and departure_mileage:
            mileage = arrival_mileage - departure_mileage
        
        record = DrivingRecord(
            record_number=generate_record_number(),
            vehicle_id=vehicle_id,
            driver_name=driver_name,
            departure_place=departure_place,
            destination=destination,
            departure_time=datetime.strptime(departure_time, '%Y-%m-%dT%H:%M') if departure_time else None,
            arrival_time=datetime.strptime(arrival_time, '%Y-%m-%dT%H:%M') if arrival_time else None,
            departure_mileage=departure_mileage,
            arrival_mileage=arrival_mileage,
            mileage=mileage,
            purpose=purpose,
            remark=remark
        )
        
        if arrival_mileage:
            vehicle = Vehicle.query.get(vehicle_id)
            vehicle.current_mileage = arrival_mileage
        
        db.session.add(record)
        db.session.commit()
        
        flash('行驶记录创建成功。', 'success')
        return redirect(url_for('records.list'))
    
    vehicles = Vehicle.query.all()
    return render_template('records/form.html', record=None, vehicles=vehicles, title='添加行驶记录')

@records.route('/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def edit(record_id):
    record = DrivingRecord.query.get_or_404(record_id)
    
    if request.method == 'POST':
        record.vehicle_id = request.form.get('vehicle_id', type=int)
        record.driver_name = request.form.get('driver_name')
        record.departure_place = request.form.get('departure_place')
        record.destination = request.form.get('destination')
        
        departure_time = request.form.get('departure_time')
        record.departure_time = datetime.strptime(departure_time, '%Y-%m-%dT%H:%M') if departure_time else None
        
        arrival_time = request.form.get('arrival_time')
        record.arrival_time = datetime.strptime(arrival_time, '%Y-%m-%dT%H:%M') if arrival_time else None
        
        record.departure_mileage = request.form.get('departure_mileage', type=float)
        record.arrival_mileage = request.form.get('arrival_mileage', type=float)
        record.purpose = request.form.get('purpose')
        record.remark = request.form.get('remark')
        
        if record.arrival_mileage and record.departure_mileage:
            record.mileage = record.arrival_mileage - record.departure_mileage
        
        db.session.commit()
        flash('行驶记录更新成功。', 'success')
        return redirect(url_for('records.detail', record_id=record.id))
    
    vehicles = Vehicle.query.all()
    return render_template('records/form.html', record=record, vehicles=vehicles, title='编辑行驶记录')
