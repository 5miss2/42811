from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    real_name = db.Column(db.String(64), nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), nullable=False, default='user')
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    applications = db.relationship('Application', backref='applicant', lazy='dynamic')
    dispatches = db.relationship('Dispatch', backref='dispatcher', lazy='dynamic')
    maintenance_records = db.relationship('Maintenance', backref='operator', lazy='dynamic')
    expense_records = db.relationship('Expense', backref='operator', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_dispatcher(self):
        return self.role in ['admin', 'dispatcher']

class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    plate_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    vehicle_type = db.Column(db.String(50), nullable=False)
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    color = db.Column(db.String(30))
    purchase_date = db.Column(db.Date)
    purchase_price = db.Column(db.Float, default=0.0)
    current_mileage = db.Column(db.Float, default=0.0)
    fuel_type = db.Column(db.String(20))
    engine_number = db.Column(db.String(50))
    chassis_number = db.Column(db.String(50))
    status = db.Column(db.String(20), default='available')
    insurance_expiry = db.Column(db.Date)
    inspection_expiry = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    remarks = db.Column(db.Text)
    
    applications = db.relationship('Application', backref='vehicle', lazy='dynamic')
    dispatches = db.relationship('Dispatch', backref='vehicle', lazy='dynamic')
    driving_records = db.relationship('DrivingRecord', backref='vehicle', lazy='dynamic')
    fuel_records = db.relationship('FuelRecord', backref='vehicle', lazy='dynamic')
    maintenance_records = db.relationship('Maintenance', backref='vehicle', lazy='dynamic')
    expense_records = db.relationship('Expense', backref='vehicle', lazy='dynamic')

class Application(db.Model):
    __tablename__ = 'applications'
    
    id = db.Column(db.Integer, primary_key=True)
    application_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    applicant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'))
    purpose = db.Column(db.String(200), nullable=False)
    departure_place = db.Column(db.String(100))
    destination = db.Column(db.String(100), nullable=False)
    departure_time = db.Column(db.DateTime, nullable=False)
    return_time = db.Column(db.DateTime, nullable=False)
    passenger_count = db.Column(db.Integer, default=1)
    passengers = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    dispatches = db.relationship('Dispatch', backref='application', lazy='dynamic')

class Dispatch(db.Model):
    __tablename__ = 'dispatches'
    
    id = db.Column(db.Integer, primary_key=True)
    dispatch_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    dispatcher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    driver_name = db.Column(db.String(64))
    driver_phone = db.Column(db.String(20))
    departure_mileage = db.Column(db.Float)
    return_mileage = db.Column(db.Float)
    status = db.Column(db.String(20), default='dispatched')
    dispatch_time = db.Column(db.DateTime, default=datetime.utcnow)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    driving_records = db.relationship('DrivingRecord', backref='dispatch', lazy='dynamic')

class DrivingRecord(db.Model):
    __tablename__ = 'driving_records'
    
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    dispatch_id = db.Column(db.Integer, db.ForeignKey('dispatches.id'))
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    driver_name = db.Column(db.String(64))
    departure_place = db.Column(db.String(100))
    destination = db.Column(db.String(100))
    departure_time = db.Column(db.DateTime)
    arrival_time = db.Column(db.DateTime)
    departure_mileage = db.Column(db.Float)
    arrival_mileage = db.Column(db.Float)
    mileage = db.Column(db.Float, default=0.0)
    purpose = db.Column(db.String(200))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class FuelRecord(db.Model):
    __tablename__ = 'fuel_records'
    
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    fuel_date = db.Column(db.Date, nullable=False)
    fuel_type = db.Column(db.String(20))
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    odometer = db.Column(db.Float)
    fuel_station = db.Column(db.String(100))
    operator = db.Column(db.String(64))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Maintenance(db.Model):
    __tablename__ = 'maintenance'
    
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    maintenance_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    maintenance_date = db.Column(db.Date, nullable=False)
    odometer = db.Column(db.Float)
    cost = db.Column(db.Float, default=0.0)
    service_provider = db.Column(db.String(100))
    status = db.Column(db.String(20), default='completed')
    next_maintenance_date = db.Column(db.Date)
    next_maintenance_mileage = db.Column(db.Float)
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'))
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    expense_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200))
    expense_date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50))
    invoice_number = db.Column(db.String(50))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
