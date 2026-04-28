from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import FuelRecord, Vehicle
from app import db
from auth import dispatcher_required
from datetime import datetime
from sqlalchemy import func

fuel = Blueprint('fuel', __name__)

def generate_fuel_number():
    today = datetime.now().strftime('%Y%m%d')
    count = FuelRecord.query.filter(
        FuelRecord.record_number.like(f'JY{today}%')
    ).count()
    return f'JY{today}{count + 1:04d}'

@fuel.route('/')
@login_required
def list():
    vehicle_filter = request.args.get('vehicle_id', '', type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search = request.args.get('search', '')
    
    query = FuelRecord.query
    
    if vehicle_filter:
        query = query.filter_by(vehicle_id=vehicle_filter)
    
    if start_date:
        query = query.filter(FuelRecord.fuel_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(FuelRecord.fuel_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if search:
        query = query.filter(
            FuelRecord.record_number.contains(search) |
            FuelRecord.fuel_station.contains(search)
        )
    
    fuel_records = query.order_by(FuelRecord.created_at.desc()).all()
    vehicles = Vehicle.query.all()
    
    total_quantity = db.session.query(func.sum(FuelRecord.quantity)).filter(
        FuelRecord.id.in_([r.id for r in fuel_records])
    ).scalar() or 0
    
    total_amount = db.session.query(func.sum(FuelRecord.total_amount)).filter(
        FuelRecord.id.in_([r.id for r in fuel_records])
    ).scalar() or 0
    
    return render_template('fuel/list.html',
                         records=fuel_records,
                         vehicles=vehicles,
                         vehicle_filter=vehicle_filter,
                         start_date=start_date,
                         end_date=end_date,
                         search=search,
                         total_quantity=total_quantity,
                         total_amount=total_amount)

@fuel.route('/statistics')
@login_required
@dispatcher_required
def statistics():
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', '', type=int)
    
    query = db.session.query(
        func.strftime('%Y-%m', FuelRecord.fuel_date).label('month'),
        func.sum(FuelRecord.quantity).label('total_quantity'),
        func.sum(FuelRecord.total_amount).label('total_amount')
    ).filter(
        func.strftime('%Y', FuelRecord.fuel_date) == str(year)
    )
    
    if month:
        query = query.filter(
            func.strftime('%m', FuelRecord.fuel_date) == f'{month:02d}'
        )
    
    monthly_stats = query.group_by(func.strftime('%Y-%m', FuelRecord.fuel_date)).all()
    
    vehicle_stats = db.session.query(
        Vehicle.plate_number,
        Vehicle.brand,
        Vehicle.model,
        func.sum(FuelRecord.quantity).label('total_quantity'),
        func.sum(FuelRecord.total_amount).label('total_amount')
    ).join(FuelRecord).filter(
        func.strftime('%Y', FuelRecord.fuel_date) == str(year)
    ).group_by(Vehicle.id).all()
    
    years = db.session.query(
        func.strftime('%Y', FuelRecord.fuel_date).label('year')
    ).distinct().order_by('year').all()
    years = [int(y[0]) for y in years] if years else [datetime.now().year]
    
    return render_template('fuel/statistics.html',
                         monthly_stats=monthly_stats,
                         vehicle_stats=vehicle_stats,
                         years=years,
                         year=year,
                         month=month)

@fuel.route('/<int:record_id>')
@login_required
def detail(record_id):
    record = FuelRecord.query.get_or_404(record_id)
    return render_template('fuel/detail.html', record=record)

@fuel.route('/create', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create():
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        fuel_date = request.form.get('fuel_date')
        fuel_type = request.form.get('fuel_type')
        quantity = request.form.get('quantity', type=float)
        unit_price = request.form.get('unit_price', type=float)
        odometer = request.form.get('odometer', type=float)
        fuel_station = request.form.get('fuel_station')
        operator = request.form.get('operator')
        remark = request.form.get('remark')
        
        total_amount = quantity * unit_price if quantity and unit_price else 0
        
        record = FuelRecord(
            record_number=generate_fuel_number(),
            vehicle_id=vehicle_id,
            fuel_date=datetime.strptime(fuel_date, '%Y-%m-%d').date() if fuel_date else datetime.now().date(),
            fuel_type=fuel_type,
            quantity=quantity,
            unit_price=unit_price,
            total_amount=total_amount,
            odometer=odometer,
            fuel_station=fuel_station,
            operator=operator or current_user.real_name,
            remark=remark
        )
        
        if odometer:
            vehicle = Vehicle.query.get(vehicle_id)
            vehicle.current_mileage = odometer
        
        db.session.add(record)
        db.session.commit()
        
        flash('加油记录创建成功。', 'success')
        return redirect(url_for('fuel.list'))
    
    vehicles = Vehicle.query.all()
    return render_template('fuel/form.html', record=None, vehicles=vehicles, title='添加加油记录')

@fuel.route('/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def edit(record_id):
    record = FuelRecord.query.get_or_404(record_id)
    
    if request.method == 'POST':
        record.vehicle_id = request.form.get('vehicle_id', type=int)
        
        fuel_date = request.form.get('fuel_date')
        record.fuel_date = datetime.strptime(fuel_date, '%Y-%m-%d').date() if fuel_date else record.fuel_date
        
        record.fuel_type = request.form.get('fuel_type')
        record.quantity = request.form.get('quantity', type=float)
        record.unit_price = request.form.get('unit_price', type=float)
        record.odometer = request.form.get('odometer', type=float)
        record.fuel_station = request.form.get('fuel_station')
        record.operator = request.form.get('operator')
        record.remark = request.form.get('remark')
        
        if record.quantity and record.unit_price:
            record.total_amount = record.quantity * record.unit_price
        
        db.session.commit()
        flash('加油记录更新成功。', 'success')
        return redirect(url_for('fuel.detail', record_id=record.id))
    
    vehicles = Vehicle.query.all()
    return render_template('fuel/form.html', record=record, vehicles=vehicles, title='编辑加油记录')
