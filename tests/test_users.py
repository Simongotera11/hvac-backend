from app.models import User, db
from app.services.auth_service import hash_password


def test_create_user_success(client):
    """Test successful user creation"""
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


def test_create_user_missing_fields(client):
    """Test user creation with missing fields"""
    response = client.post('/api/v1/users/',
        json={'email': 'test@example.com'}
    )
    assert response.status_code == 400
    assert 'error' in response.get_json()


def test_create_user_invalid_email(client):
    """Test user creation with invalid email"""
    response = client.post('/api/v1/users/',
        json={
            'email': 'invalid-email',
            'password': 'password123'
        }
    )
    assert response.status_code == 400


def test_create_user_duplicate_email(client, test_user):
    """Test user creation with duplicate email"""
    response = client.post('/api/v1/users/',
        json={
            'email': 'test@example.com',
            'password': 'password123'
        }
    )
    assert response.status_code == 409
    assert 'already registered' in response.get_json()['error'].lower()


def test_get_user_success(client, test_user):
    """Test getting user by ID"""
    user_id = test_user.id
    response = client.get(f'/api/v1/users/{user_id}')
    assert response.status_code == 200
    data = response.get_json()
    assert data['email'] == test_user.email
    assert 'password_hash' not in data


def test_get_user_not_found(client):
    """Test getting non-existent user"""
    fake_uuid = '00000000-0000-0000-0000-000000000000'
    response = client.get(f'/api/v1/users/{fake_uuid}')
    assert response.status_code == 404


def test_update_user_email(client, test_user):
    """Test updating user email"""
    user_id = test_user.id
    response = client.put(f'/api/v1/users/{user_id}',
        json={'email': 'updated@example.com'}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data['email'] == 'updated@example.com'


def test_update_user_password(client, test_user):
    """Test updating user password"""
    user_id = test_user.id
    response = client.put(f'/api/v1/users/{user_id}',
        json={'password': 'newpassword123'}
    )
    assert response.status_code == 200


def test_update_user_duplicate_email(client, app, test_user):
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


def test_delete_user(client, test_user):
    """Test deleting a user"""
    user_id = test_user.id
    response = client.delete(f'/api/v1/users/{user_id}')
    assert response.status_code == 200

    # Verify user is deleted
    response = client.get(f'/api/v1/users/{user_id}')
    assert response.status_code == 404
