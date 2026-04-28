from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    db.init_app(app)
    login_manager.init_app(app)
    
    from main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from vehicles import vehicles as vehicles_blueprint
    app.register_blueprint(vehicles_blueprint, url_prefix='/vehicles')
    
    from applications import applications as applications_blueprint
    app.register_blueprint(applications_blueprint, url_prefix='/applications')
    
    from dispatches import dispatches as dispatches_blueprint
    app.register_blueprint(dispatches_blueprint, url_prefix='/dispatches')
    
    from records import records as records_blueprint
    app.register_blueprint(records_blueprint, url_prefix='/records')
    
    from fuel import fuel as fuel_blueprint
    app.register_blueprint(fuel_blueprint, url_prefix='/fuel')
    
    from maintenance import maintenance as maintenance_blueprint
    app.register_blueprint(maintenance_blueprint, url_prefix='/maintenance')
    
    from expenses import expenses as expenses_blueprint
    app.register_blueprint(expenses_blueprint, url_prefix='/expenses')
    
    return app

@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))
