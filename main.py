from flask import Blueprint, render_template
from flask_login import login_required, current_user
from models import Vehicle, Application, Dispatch, DrivingRecord, FuelRecord, Maintenance, Expense
from app import db
from datetime import datetime, timedelta
from sqlalchemy import func

main = Blueprint('main', __name__)

@main.route('/')
@login_required
def index():
    total_vehicles = Vehicle.query.count()
    available_vehicles = Vehicle.query.filter_by(status='available').count()
    in_use_vehicles = Vehicle.query.filter_by(status='in_use').count()
    maintenance_vehicles = Vehicle.query.filter_by(status='maintenance').count()
    
    pending_applications = Application.query.filter_by(status='pending').count()
    today = datetime.utcnow().date()
    start_of_month = today.replace(day=1)
    
    monthly_fuel = db.session.query(func.sum(FuelRecord.total_amount)).filter(
        FuelRecord.fuel_date >= start_of_month
    ).scalar() or 0
    
    monthly_expense = db.session.query(func.sum(Expense.amount)).filter(
        Expense.expense_date >= start_of_month
    ).scalar() or 0
    
    recent_applications = Application.query.order_by(
        Application.created_at.desc()
    ).limit(5).all()
    
    return render_template('index.html',
                         total_vehicles=total_vehicles,
                         available_vehicles=available_vehicles,
                         in_use_vehicles=in_use_vehicles,
                         maintenance_vehicles=maintenance_vehicles,
                         pending_applications=pending_applications,
                         monthly_fuel=monthly_fuel,
                         monthly_expense=monthly_expense,
                         recent_applications=recent_applications)
