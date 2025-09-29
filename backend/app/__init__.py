from flask import Flask
from app.config import Config
from app.api.routes import api_bp
from flask_cors import CORS
from app.config import Config
def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, origins=[Config.FRONTEND_URL])  # Enable CORS for the specified frontend URL
    
    # Register blueprints
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    
    return app