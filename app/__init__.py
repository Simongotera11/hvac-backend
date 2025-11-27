from flask import Flask
from app.config import Config
from app.api.routes import api_bp
from app.api.user import user_bp
from app.services.auth_service import auth_bp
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
    PORT = os.getenv("port")
    DBNAME = os.getenv("dbname")
    
    print(f"Loaded ENV - User: {USER}, Host: {HOST}, Port: {PORT}, DB: {DBNAME}", flush=True)
    
    # Construct the SQLAlchemy connection string with SSL
    DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"
    
    # Configure Flask app
    app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ECHO"] = True  # Enable SQL logging
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "connect_args": {"sslmode": "require"}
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
    
    print("? CORS configured", flush=True)
    
    # Initialize database and migrations
    print("Initializing database...", flush=True)
    db.init_app(app)
    print("? Database init_app completed", flush=True)
    
    Migrate(app, db)
    print("? Migrate configured", flush=True)
    
    print(f"? Database initialized with URI: {DATABASE_URL[:50]}...", flush=True)
    
    # Register blueprints
    print("Registering blueprints...", flush=True)
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    print("? api_bp registered", flush=True)
    
    app.register_blueprint(user_bp, url_prefix='/api/v1/users')
    print("? user_bp registered", flush=True)
    
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    print("? auth_bp registered", flush=True)
    
   # CLI command to create tables
    @app.cli.command()
    def create_tables():
        """Create all database tables."""
        with app.app_context():
            db.create_all()
            print("? All tables created successfully!")
    
    return app