from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import Vehicle
from app import db
from auth import admin_required, dispatcher_required
from datetime import datetime

vehicles = Blueprint('vehicles', __name__)

def generate_vehicle_number():
    count = Vehicle.query.count()
    return f'V{datetime.now().strftime("%Y%m%d")}{count + 1:04d}'

@vehicles.route('/')
@login_required
def list():
    status_filter = request.args.get('status', '')
    vehicle_type_filter = request.args.get('vehicle_type', '')
    search = request.args.get('search', '')
    
    query = Vehicle.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if vehicle_type_filter:
        query = query.filter_by(vehicle_type=vehicle_type_filter)
    
    if search:
        query = query.filter(
            Vehicle.plate_number.contains(search) |
            Vehicle.brand.contains(search) |
            Vehicle.model.contains(search)
        )
    
    vehicles_list = query.order_by(Vehicle.created_at.desc()).all()
    
    vehicle_types = db.session.query(Vehicle.vehicle_type).distinct().all()
    vehicle_types = [vt[0] for vt in vehicle_types]
    
    return render_template('vehicles/list.html',
                         vehicles=vehicles_list,
                         status_filter=status_filter,
                         vehicle_type_filter=vehicle_type_filter,
                         vehicle_types=vehicle_types,
                         search=search)

@vehicles.route('/<int:vehicle_id>')
@login_required
def detail(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    return render_template('vehicles/detail.html', vehicle=vehicle)

@vehicles.route('/create', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create():
    if request.method == 'POST':
        plate_number = request.form.get('plate_number')
        vehicle_type = request.form.get('vehicle_type')
        brand = request.form.get('brand')
        model = request.form.get('model')
        color = request.form.get('color')
        fuel_type = request.form.get('fuel_type')
        engine_number = request.form.get('engine_number')
        chassis_number = request.form.get('chassis_number')
        current_mileage = request.form.get('current_mileage', 0, type=float)
        purchase_date = request.form.get('purchase_date')
        purchase_price = request.form.get('purchase_price', 0, type=float)
        insurance_expiry = request.form.get('insurance_expiry')
        inspection_expiry = request.form.get('inspection_expiry')
        remarks = request.form.get('remarks')
        
        existing = Vehicle.query.filter_by(plate_number=plate_number).first()
        if existing:
            flash('车牌号已存在。', 'danger')
            return redirect(url_for('vehicles.create'))
        
        vehicle = Vehicle(
            plate_number=plate_number,
            vehicle_type=vehicle_type,
            brand=brand,
            model=model,
            color=color,
            fuel_type=fuel_type,
            engine_number=engine_number,
            chassis_number=chassis_number,
            current_mileage=current_mileage,
            purchase_date=datetime.strptime(purchase_date, '%Y-%m-%d').date() if purchase_date else None,
            purchase_price=purchase_price,
            insurance_expiry=datetime.strptime(insurance_expiry, '%Y-%m-%d').date() if insurance_expiry else None,
            inspection_expiry=datetime.strptime(inspection_expiry, '%Y-%m-%d').date() if inspection_expiry else None,
            remarks=remarks
        )
        
        db.session.add(vehicle)
        db.session.commit()
        
        flash('车辆档案创建成功。', 'success')
        return redirect(url_for('vehicles.list'))
    
    return render_template('vehicles/form.html', vehicle=None, title='添加车辆')

@vehicles.route('/<int:vehicle_id>/edit', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def edit(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    if request.method == 'POST':
        vehicle.plate_number = request.form.get('plate_number')
        vehicle.vehicle_type = request.form.get('vehicle_type')
        vehicle.brand = request.form.get('brand')
        vehicle.model = request.form.get('model')
        vehicle.color = request.form.get('color')
        vehicle.fuel_type = request.form.get('fuel_type')
        vehicle.engine_number = request.form.get('engine_number')
        vehicle.chassis_number = request.form.get('chassis_number')
        vehicle.current_mileage = request.form.get('current_mileage', 0, type=float)
        vehicle.status = request.form.get('status')
        
        purchase_date = request.form.get('purchase_date')
        vehicle.purchase_date = datetime.strptime(purchase_date, '%Y-%m-%d').date() if purchase_date else None
        
        vehicle.purchase_price = request.form.get('purchase_price', 0, type=float)
        
        insurance_expiry = request.form.get('insurance_expiry')
        vehicle.insurance_expiry = datetime.strptime(insurance_expiry, '%Y-%m-%d').date() if insurance_expiry else None
        
        inspection_expiry = request.form.get('inspection_expiry')
        vehicle.inspection_expiry = datetime.strptime(inspection_expiry, '%Y-%m-%d').date() if inspection_expiry else None
        
        vehicle.remarks = request.form.get('remarks')
        
        db.session.commit()
        flash('车辆信息更新成功。', 'success')
        return redirect(url_for('vehicles.detail', vehicle_id=vehicle.id))
    
    return render_template('vehicles/form.html', vehicle=vehicle, title='编辑车辆')

@vehicles.route('/<int:vehicle_id>/status/<status>')
@login_required
@dispatcher_required
def change_status(vehicle_id, status):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    vehicle.status = status
    db.session.commit()
    flash(f'车辆状态已更改为：{status}', 'success')
    return redirect(url_for('vehicles.detail', vehicle_id=vehicle.id))
