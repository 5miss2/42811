from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import Expense, Vehicle
from app import db
from auth import admin_required, dispatcher_required
from datetime import datetime
from sqlalchemy import func

expenses = Blueprint('expenses', __name__)

def generate_expense_number():
    today = datetime.now().strftime('%Y%m%d')
    count = Expense.query.filter(
        Expense.record_number.like(f'FY{today}%')
    ).count()
    return f'FY{today}{count + 1:04d}'

@expenses.route('/')
@login_required
@dispatcher_required
def list():
    vehicle_filter = request.args.get('vehicle_id', '', type=int)
    expense_type_filter = request.args.get('expense_type', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search = request.args.get('search', '')
    
    query = Expense.query
    
    if vehicle_filter:
        query = query.filter_by(vehicle_id=vehicle_filter)
    
    if expense_type_filter:
        query = query.filter_by(expense_type=expense_type_filter)
    
    if start_date:
        query = query.filter(Expense.expense_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(Expense.expense_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if search:
        query = query.filter(
            Expense.record_number.contains(search) |
            Expense.description.contains(search) |
            Expense.invoice_number.contains(search)
        )
    
    expense_records = query.order_by(Expense.created_at.desc()).all()
    vehicles = Vehicle.query.all()
    
    expense_types = db.session.query(Expense.expense_type).distinct().all()
    expense_types = [et[0] for et in expense_types]
    
    total_amount = db.session.query(func.sum(Expense.amount)).filter(
        Expense.id.in_([r.id for r in expense_records])
    ).scalar() or 0
    
    type_summary = db.session.query(
        Expense.expense_type,
        func.sum(Expense.amount).label('total')
    ).filter(
        Expense.id.in_([r.id for r in expense_records])
    ).group_by(Expense.expense_type).all()
    
    return render_template('expenses/list.html',
                         records=expense_records,
                         vehicles=vehicles,
                         expense_types=expense_types,
                         vehicle_filter=vehicle_filter,
                         expense_type_filter=expense_type_filter,
                         start_date=start_date,
                         end_date=end_date,
                         search=search,
                         total_amount=total_amount,
                         type_summary=type_summary)

@expenses.route('/statistics')
@login_required
@dispatcher_required
def statistics():
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', '', type=int)
    vehicle_id = request.args.get('vehicle_id', '', type=int)
    
    query = db.session.query(
        func.strftime('%Y-%m', Expense.expense_date).label('month'),
        Expense.expense_type,
        func.sum(Expense.amount).label('total_amount')
    ).filter(
        func.strftime('%Y', Expense.expense_date) == str(year)
    )
    
    if month:
        query = query.filter(
            func.strftime('%m', Expense.expense_date) == f'{month:02d}'
        )
    
    if vehicle_id:
        query = query.filter_by(vehicle_id=vehicle_id)
    
    monthly_stats = query.group_by(
        func.strftime('%Y-%m', Expense.expense_date),
        Expense.expense_type
    ).all()
    
    type_stats = db.session.query(
        Expense.expense_type,
        func.sum(Expense.amount).label('total_amount')
    ).filter(
        func.strftime('%Y', Expense.expense_date) == str(year)
    )
    
    if month:
        type_stats = type_stats.filter(
            func.strftime('%m', Expense.expense_date) == f'{month:02d}'
        )
    
    if vehicle_id:
        type_stats = type_stats.filter_by(vehicle_id=vehicle_id)
    
    type_stats = type_stats.group_by(Expense.expense_type).all()
    
    vehicle_stats = db.session.query(
        Vehicle.plate_number,
        Vehicle.brand,
        Vehicle.model,
        func.sum(Expense.amount).label('total_amount')
    ).outerjoin(Expense).filter(
        func.strftime('%Y', Expense.expense_date) == str(year)
    ).group_by(Vehicle.id).all()
    
    years = db.session.query(
        func.strftime('%Y', Expense.expense_date).label('year')
    ).distinct().order_by('year').all()
    years = [int(y[0]) for y in years] if years else [datetime.now().year]
    
    vehicles = Vehicle.query.all()
    
    return render_template('expenses/statistics.html',
                         monthly_stats=monthly_stats,
                         type_stats=type_stats,
                         vehicle_stats=vehicle_stats,
                         years=years,
                         year=year,
                         month=month,
                         vehicles=vehicles,
                         vehicle_id=vehicle_id)

@expenses.route('/<int:record_id>')
@login_required
@dispatcher_required
def detail(record_id):
    record = Expense.query.get_or_404(record_id)
    return render_template('expenses/detail.html', record=record)

@expenses.route('/create', methods=['GET', 'POST'])
@login_required
@dispatcher_required
def create():
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int) or None
        expense_type = request.form.get('expense_type')
        description = request.form.get('description')
        expense_date = request.form.get('expense_date')
        amount = request.form.get('amount', type=float)
        payment_method = request.form.get('payment_method')
        invoice_number = request.form.get('invoice_number')
        remark = request.form.get('remark')
        
        record = Expense(
            record_number=generate_expense_number(),
            vehicle_id=vehicle_id,
            operator_id=current_user.id,
            expense_type=expense_type,
            description=description,
            expense_date=datetime.strptime(expense_date, '%Y-%m-%d').date() if expense_date else datetime.now().date(),
            amount=amount,
            payment_method=payment_method,
            invoice_number=invoice_number,
            remark=remark
        )
        
        db.session.add(record)
        db.session.commit()
        
        flash('费用记录创建成功。', 'success')
        return redirect(url_for('expenses.list'))
    
    vehicles = Vehicle.query.all()
    return render_template('expenses/form.html', record=None, vehicles=vehicles, title='添加费用记录')

@expenses.route('/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit(record_id):
    record = Expense.query.get_or_404(record_id)
    
    if request.method == 'POST':
        vehicle_id = request.form.get('vehicle_id', type=int)
        record.vehicle_id = vehicle_id if vehicle_id else None
        record.expense_type = request.form.get('expense_type')
        record.description = request.form.get('description')
        
        expense_date = request.form.get('expense_date')
        record.expense_date = datetime.strptime(expense_date, '%Y-%m-%d').date() if expense_date else record.expense_date
        
        record.amount = request.form.get('amount', type=float)
        record.payment_method = request.form.get('payment_method')
        record.invoice_number = request.form.get('invoice_number')
        record.remark = request.form.get('remark')
        
        db.session.commit()
        flash('费用记录更新成功。', 'success')
        return redirect(url_for('expenses.detail', record_id=record.id))
    
    vehicles = Vehicle.query.all()
    return render_template('expenses/form.html', record=record, vehicles=vehicles, title='编辑费用记录')
