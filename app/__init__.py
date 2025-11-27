from flask import Flask
from app.config import Config
from app.api.routes import api_bp
from app.api.user import user_bp
from app.services.auth_service import auth_bp
from app.frontend.routes import frontend_bp  # Add frontend blueprint
from flask_cors import CORS
from flask_migrate import Migrate
from app.models import db
from dotenv import load_dotenv
import os

# Load environment variables ONCE at module level
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # Fetch database connection variables
    USER = os.getenv("user")
    PASSWORD = os.getenv("password")
    HOST = os.getenv("host")
    PORT = os.getenv("db_port")
    DBNAME = os.getenv("dbname")
    
   
    # Construct the SQLAlchemy connection string with SSL
    DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"
    
    # Configure Flask app
    app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ECHO"] = True  # Enable SQL logging
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "connect_args": {
            "sslmode": "require",
            "gssencmode": "disable"  # Helps with some connection issues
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
    
    
    # Initialize database and migrations
   
    db.init_app(app)
    
    # TEMPORARILY COMMENT OUT MIGRATE TO TEST
    # Migrate(app, db)
    # print("? Migrate configured", flush=True)
    
   

    app.register_blueprint(api_bp, url_prefix='/api/v1')
  
    
    app.register_blueprint(user_bp, url_prefix='/api/v1/users')
   
    
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(frontend_bp)  # Register frontend blueprint
    
    
    # CLI command to create tables
    @app.cli.command()
    def create_tables():
        """Create all database tables."""
        with app.app_context():
            db.create_all()
            print("? All tables created successfully!")
    
    
    
    return app