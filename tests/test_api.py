import pytest
from app import create_app
from app.models import db, User, ChatSession, ChatMessage
from app.services.auth_service import hash_password, create_token
from unittest.mock import patch, MagicMock

@pytest.fixture
def app():
    """Create application for testing"""
    app = create_app()
    
    # Configure for testing
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SECRET_KEY'] = 'test-secret-key'
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    """Create a test client"""
    return app.test_client()

@pytest.fixture
def test_user(app):
    """Create a test user"""
    with app.app_context():
        user = User(
            email='test@example.com',
            password_hash=hash_password('testpassword123')
        )
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        return user

@pytest.fixture
def auth_token(app, test_user):
    """Generate JWT token for test user"""
    with app.app_context():
        # Ensure user is attached to current session
        user = db.session.merge(test_user)
        return create_token(user.id, app.config['SECRET_KEY'])

@pytest.fixture
def auth_headers(auth_token):
    """Generate authorization headers"""
    return {
        'Authorization': f'Bearer {auth_token}',
        'Content-Type': 'application/json'
    }

@pytest.fixture
def test_session(app, test_user):
    """Create a test chat session"""
    with app.app_context():
        # Ensure test_user is attached to current session
        user = db.session.merge(test_user)
        session = ChatSession(
            user_id=user.id,
            title='Test Session'
        )
        db.session.add(session)
        db.session.commit()
        db.session.refresh(session)
        return session


# ==========================================
# USER ENDPOINT TESTS
# ==========================================

class TestUserEndpoints:
    """Test user CRUD operations"""
    
    def test_create_user_success(self, client, app):
        """Test successful user creation"""
        with app.app_context():
            response = client.post('/api/v1/users/', 
                json={
                    'email': 'newuser@example.com',
                    'password': 'password123'
                }
            )
            assert response.status_code == 201
            data = response.get_json()
            assert data['email'] == 'newuser@example.com'
            assert 'id' in data
            assert 'password' not in data
    
    def test_create_user_missing_fields(self, client, app):
        """Test user creation with missing fields"""
        with app.app_context():
            response = client.post('/api/v1/users/', 
                json={'email': 'test@example.com'}
            )
            assert response.status_code == 400
            assert 'error' in response.get_json()
    
    def test_create_user_invalid_email(self, client, app):
        """Test user creation with invalid email"""
        with app.app_context():
            response = client.post('/api/v1/users/', 
                json={
                    'email': 'invalid-email',
                    'password': 'password123'
                }
            )
            assert response.status_code == 400
    
    def test_create_user_duplicate_email(self, client, app, test_user):
        """Test user creation with duplicate email"""
        with app.app_context():
            response = client.post('/api/v1/users/', 
                json={
                    'email': 'test@example.com',
                    'password': 'password123'
                }
            )
            assert response.status_code == 409
            assert 'already registered' in response.get_json()['error'].lower()
    
    def test_get_user_success(self, client, app, test_user):
        """Test getting user by ID"""
        with app.app_context():
            user_id = test_user.id
            response = client.get(f'/api/v1/users/{user_id}')
            assert response.status_code == 200
            data = response.get_json()
            assert data['email'] == test_user.email
            assert 'password_hash' not in data
    
    def test_get_user_not_found(self, client, app):
        """Test getting non-existent user"""
        with app.app_context():
            fake_uuid = '00000000-0000-0000-0000-000000000000'
            response = client.get(f'/api/v1/users/{fake_uuid}')
            assert response.status_code == 404
    
    def test_update_user_email(self, client, app, test_user):
        """Test updating user email"""
        with app.app_context():
            user_id = test_user.id
            response = client.put(f'/api/v1/users/{user_id}',
                json={'email': 'updated@example.com'}
            )
            assert response.status_code == 200
            data = response.get_json()
            assert data['email'] == 'updated@example.com'
    
    def test_update_user_password(self, client, app, test_user):
        """Test updating user password"""
        with app.app_context():
            user_id = test_user.id
            response = client.put(f'/api/v1/users/{user_id}',
                json={'password': 'newpassword123'}
            )
            assert response.status_code == 200
    
    def test_update_user_duplicate_email(self, client, app, test_user):
        """Test updating to existing email"""
        with app.app_context():
            # Create another user
            user2 = User(
                email='other@example.com',
                password_hash=hash_password('password')
            )
            db.session.add(user2)
            db.session.commit()
            
            user_id = test_user.id
            response = client.put(f'/api/v1/users/{user_id}',
                json={'email': 'other@example.com'}
            )
            assert response.status_code == 409
    
    def test_delete_user(self, client, app, test_user):
        """Test deleting a user"""
        with app.app_context():
            user_id = test_user.id
            response = client.delete(f'/api/v1/users/{user_id}')
            assert response.status_code == 200
            
            # Verify user is deleted
            response = client.get(f'/api/v1/users/{user_id}')
            assert response.status_code == 404


# ==========================================
# AUTH ENDPOINT TESTS
# ==========================================

class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    def test_login_success(self, client, app, test_user):
        """Test successful login"""
        with app.app_context():
            response = client.post('/api/v1/auth/login',
                json={
                    'email': 'test@example.com',
                    'password': 'testpassword123'
                }
            )
            assert response.status_code == 200
            data = response.get_json()
            assert 'access_token' in data
            assert data['token_type'] == 'bearer'
            assert 'expires_in' in data
    
    def test_login_missing_email(self, client, app):
        """Test login with missing email"""
        with app.app_context():
            response = client.post('/api/v1/auth/login',
                json={'password': 'password123'}
            )
            assert response.status_code == 400
    
    def test_login_missing_password(self, client, app):
        """Test login with missing password"""
        with app.app_context():
            response = client.post('/api/v1/auth/login',
                json={'email': 'test@example.com'}
            )
            assert response.status_code == 400
    
    def test_login_invalid_email(self, client, app):
        """Test login with non-existent email"""
        with app.app_context():
            response = client.post('/api/v1/auth/login',
                json={
                    'email': 'nonexistent@example.com',
                    'password': 'password123'
                }
            )
            assert response.status_code == 401
    
    def test_login_wrong_password(self, client, app, test_user):
        """Test login with wrong password"""
        with app.app_context():
            response = client.post('/api/v1/auth/login',
                json={
                    'email': 'test@example.com',
                    'password': 'wrongpassword'
                }
            )
            assert response.status_code == 401
    
    def test_protected_endpoint_no_token(self, client, app):
        """Test accessing protected endpoint without token"""
        with app.app_context():
            response = client.get('/api/v1/sessions')
            assert response.status_code == 401
    
    def test_protected_endpoint_invalid_token(self, client, app):
        """Test accessing protected endpoint with invalid token"""
        with app.app_context():
            headers = {'Authorization': 'Bearer invalid_token_here'}
            response = client.get('/api/v1/sessions', headers=headers)
            assert response.status_code == 401
    
    def test_protected_endpoint_malformed_header(self, client, app):
        """Test accessing protected endpoint with malformed auth header"""
        with app.app_context():
            headers = {'Authorization': 'InvalidFormat token'}
            response = client.get('/api/v1/sessions', headers=headers)
            assert response.status_code == 401


    
   




if __name__ == '__main__':
    pytest.main([__file__, '-v'])