def test_login_success(client, test_user):
    """Test successful login"""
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


def test_login_missing_email(client):
    """Test login with missing email"""
    response = client.post('/api/v1/auth/login',
        json={'password': 'password123'}
    )
    assert response.status_code == 400


def test_login_missing_password(client):
    """Test login with missing password"""
    response = client.post('/api/v1/auth/login',
        json={'email': 'test@example.com'}
    )
    assert response.status_code == 400


def test_login_invalid_email(client):
    """Test login with non-existent email"""
    response = client.post('/api/v1/auth/login',
        json={
            'email': 'nonexistent@example.com',
            'password': 'password123'
        }
    )
    assert response.status_code == 401


def test_login_wrong_password(client, test_user):
    """Test login with wrong password"""
    response = client.post('/api/v1/auth/login',
        json={
            'email': 'test@example.com',
            'password': 'wrongpassword'
        }
    )
    assert response.status_code == 401


def test_protected_endpoint_no_token(client):
    """Test accessing protected endpoint without token"""
    response = client.get('/api/v1/sessions')
    assert response.status_code == 401


def test_protected_endpoint_invalid_token(client):
    """Test accessing protected endpoint with invalid token"""
    headers = {'Authorization': 'Bearer invalid_token_here'}
    response = client.get('/api/v1/sessions', headers=headers)
    assert response.status_code == 401


def test_protected_endpoint_malformed_header(client):
    """Test accessing protected endpoint with malformed auth header"""
    headers = {'Authorization': 'InvalidFormat token'}
    response = client.get('/api/v1/sessions', headers=headers)
    assert response.status_code == 401
