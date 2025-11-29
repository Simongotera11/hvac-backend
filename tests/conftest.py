import uuid
from sqlalchemy.engine import Engine
from sqlalchemy import event

@event.listens_for(Engine, "before_cursor_execute")
def convert_uuid(conn, cursor, statement, parameters, context, executemany):
    if isinstance(parameters, (list, tuple)):
        parameters = [
            str(p) if isinstance(p, uuid.UUID) else p
            for p in parameters
        ]
    elif isinstance(parameters, dict):
        for k, v in parameters.items():
            if isinstance(v, uuid.UUID):
                parameters[k] = str(v)
    return statement, parameters

import sys
import os

# Add the parent directory to the path so we can import app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from app import create_app
from app.models import db


def pytest_configure(config):
    """Configure pytest - set test mode"""
    # Set environment variable to indicate we're in test mode
    os.environ['TESTING'] = 'True'
    
    # Suppress warnings during tests
    import warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    warnings.filterwarnings("ignore", category=UserWarning)


@pytest.fixture(scope='function')
def app():
    """Create application for the tests with isolated test database."""
    # Force test configuration and override database
    os.environ['TESTING'] = 'True'
    
    _app = create_app()
    
    # Override ALL database configuration for tests
    _app.config['TESTING'] = True
    _app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    _app.config['SECRET_KEY'] = 'test-secret-key-do-not-use-in-production'
    _app.config['WTF_CSRF_ENABLED'] = False
    _app.config['SQLALCHEMY_ECHO'] = False  # Disable SQL logging in tests
    
    # Remove any existing engine options that might point to PostgreSQL
    if 'SQLALCHEMY_ENGINE_OPTIONS' in _app.config:
        _app.config.pop('SQLALCHEMY_ENGINE_OPTIONS')
    
    ctx = _app.app_context()
    ctx.push()

    # Create all tables
    db.create_all()

    yield _app

    # Clean up
    db.session.remove()
    db.drop_all()
    ctx.pop()


@pytest.fixture(scope='function')
def db_session(app):
    """Create a new database session for a test."""
    return db