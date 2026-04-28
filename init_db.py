from app import create_app, db
from models import User, Vehicle
from datetime import datetime

app = create_app()

with app.app_context():
    db.create_all()
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            real_name='系统管理员',
            role='admin',
            department='综合管理部',
            phone='13800000000'
        )
        admin.set_password('admin123')
        db.session.add(admin)
    
    dispatcher = User.query.filter_by(username='dispatcher').first()
    if not dispatcher:
        dispatcher = User(
            username='dispatcher',
            real_name='调度员',
            role='dispatcher',
            department='调度中心',
            phone='13800000001'
        )
        dispatcher.set_password('123456')
        db.session.add(dispatcher)
    
    user = User.query.filter_by(username='user').first()
    if not user:
        user = User(
            username='user',
            real_name='普通用户',
            role='user',
            department='业务部',
            phone='13800000002'
        )
        user.set_password('123456')
        db.session.add(user)
    
    vehicles = [
        {
            'plate_number': '京A12345',
            'vehicle_type': '轿车',
            'brand': '奥迪',
            'model': 'A6L',
            'color': '黑色',
            'fuel_type': '汽油',
            'status': 'available',
            'current_mileage': 50000.0
        },
        {
            'plate_number': '京B67890',
            'vehicle_type': 'SUV',
            'brand': '丰田',
            'model': '汉兰达',
            'color': '白色',
            'fuel_type': '汽油',
            'status': 'available',
            'current_mileage': 30000.0
        },
        {
            'plate_number': '京C11111',
            'vehicle_type': '商务车',
            'brand': '别克',
            'model': 'GL8',
            'color': '银色',
            'fuel_type': '汽油',
            'status': 'available',
            'current_mileage': 80000.0
        }
    ]
    
    for v in vehicles:
        existing = Vehicle.query.filter_by(plate_number=v['plate_number']).first()
        if not existing:
            vehicle = Vehicle(**v)
            db.session.add(vehicle)
    
    db.session.commit()
    print('数据库初始化完成！')
    print('默认账号：')
    print('管理员：admin / admin123')
    print('调度员：dispatcher / 123456')
    print('普通用户：user / 123456')
