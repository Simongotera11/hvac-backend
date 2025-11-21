from flask import Flask
from app.config import Config
from app.api.routes import api_bp
from app.api.user import user_bp
from flask_cors import CORS
from flask_migrate import Migrate
from app.config import Config
import os
from app.models import db

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, origins=[Config.FRONTEND_URL])  # Enable CORS for the specified frontend URL
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DB_URL")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev_change_me")
    app.config["ACCESS_TOKEN_MINUTES"] = int(os.getenv("ACCESS_TOKEN_MINUTES", 30))
    
    # Register blueprints
    Migrate(app, db)
    db.init_app(app)
    
    # Create all tables
    with app.app_context():
        db.create_all()
    

	
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(user_bp, url_prefix='/api/v1/users')
    
    return app