from flask import Flask
from app.config import Config
from app.api.routes import api_bp
from app.api.user import user_bp
from app.services.auth_service import auth_bp
from app.frontend.routes import frontend_bp
from flask_cors import CORS
from flask_migrate import Migrate
from app.models import db
from dotenv import load_dotenv
import os

# Load environment variables ONCE at module level
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # Check if we're in testing mode FIRST
    if os.getenv('TESTING') == 'True':
        # Use SQLite for testing
        app.config["SQLALCHEMY_DATABASE_URI"] = 'sqlite:///:memory:'
        app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
        app.config["SQLALCHEMY_ECHO"] = False
    else:
        # Use PostgreSQL for production/development
        USER = os.getenv("user")
        PASSWORD = os.getenv("password")
        HOST = os.getenv("host")
        PORT = os.getenv("db_port")
        DBNAME = os.getenv("dbname")
        
        # Construct the SQLAlchemy connection string with SSL
        DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"
        
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
        app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
        app.config["SQLALCHEMY_ECHO"] = False
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "pool_size": 10,
            "pool_recycle": 3600,
            "pool_pre_ping": True,
            "max_overflow": 20,
            "connect_args": {
                "sslmode": "require",
                "gssencmode": "disable",
                "connect_timeout": 10
            }
        }
    
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev_change_me")
    app.config["ACCESS_TOKEN_MINUTES"] = int(os.getenv("ACCESS_TOKEN_MINUTES", 30))
    
    # Load Azure/OpenAI config from Config class
    app.config["AZURE_SEARCH_ENDPOINT"] = Config.AZURE_SEARCH_ENDPOINT
    app.config["AZURE_SEARCH_INDEX"] = Config.AZURE_SEARCH_INDEX
    app.config["AZURE_SEARCH_KEY"] = Config.AZURE_SEARCH_KEY
    app.config["AZURE_OPENAI_ENDPOINT"] = Config.AZURE_OPENAI_ENDPOINT
    app.config["AZURE_OPENAI_KEY"] = Config.AZURE_OPENAI_KEY
    app.config["AZURE_OPENAI_DEPLOYMENT"] = Config.AZURE_OPENAI_DEPLOYMENT
    app.config["DEFAULT_TOP_K"] = Config.DEFAULT_TOP_K
    app.config["MAX_CONTEXT_LENGTH"] = Config.MAX_CONTEXT_LENGTH
    app.config["FRONTEND_URL"] = Config.FRONTEND_URL or "http://localhost:3000"
    
    # Enable CORS
    CORS(app, origins=[app.config["FRONTEND_URL"]])
    
    # Initialize database
    db.init_app(app)
    
    # Initialize Flask-Migrate (only for non-testing)
    if os.getenv('TESTING') != 'True':
        Migrate(app, db)
    
    # Register blueprints
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(user_bp, url_prefix='/api/v1/users')
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(frontend_bp)

    
    # CLI commands (only for non-testing)
    if os.getenv('TESTING') != 'True':
        @app.cli.command()
        def create_tables():
            """Create all database tables (development only)."""
            with app.app_context():
                db.create_all()
                print("? All tables created successfully!")
        
        @app.cli.command()
        def reset_db():
            """Drop and recreate all tables (development only - DESTRUCTIVE!)."""
            with app.app_context():
                print("? WARNING: This will delete ALL data!")
                confirm = input("Type 'yes' to confirm: ")
                if confirm.lower() == 'yes':
                    db.drop_all()
                    db.create_all()
                    print("? Database reset successfully!")
                else:
                    print("? Operation cancelled")
    
    return app