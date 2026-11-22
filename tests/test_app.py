import os
import tempfile
import pytest
from app import create_app

@pytest.fixture
def app():
    # Create temporary database file for tests
    db_fd, db_path = tempfile.mkstemp()
    test_app = create_app({
        'TESTING': True,
        'DATABASE': db_path,
        'SECRET_KEY': 'test-secret-key'
    })

    yield test_app

    os.close(db_fd)
    try:
        os.unlink(db_path)
    except OSError:
        pass

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

def test_health_check(client):
    """Test health check endpoint used by Docker and monitoring."""
    response = client.get('/health')
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data['status'] == 'healthy'
    assert 'Personal Diary' in json_data['service']

def test_unauthorized_redirect(client):
    """Unauthenticated users should be redirected to login."""
    response = client.get('/entries', follow_redirects=True)
    assert response.status_code == 200
    assert b'Sign In' in response.data

def test_user_registration(client):
    """Test user registration."""
    response = client.post('/register', data={
        'username': 'alice',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Registration successful' in response.data

def test_user_registration_mismatched_password(client):
    """Test registration fails with mismatched passwords."""
    response = client.post('/register', data={
        'username': 'bob',
        'password': 'password123',
        'confirm_password': 'differentpassword'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Passwords do not match' in response.data

def test_login_and_logout(client):
    """Test user login and session logout."""
    # First register
    client.post('/register', data={
        'username': 'charlie',
        'password': 'secretpassword',
        'confirm_password': 'secretpassword'
    })

    # Successful login
    response = client.post('/login', data={
        'username': 'charlie',
        'password': 'secretpassword'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Welcome back, charlie!' in response.data
    assert b'My Diary Entries' in response.data

    # Logout
    logout_resp = client.get('/logout', follow_redirects=True)
    assert logout_resp.status_code == 200
    assert b'You have been logged out' in logout_resp.data

def test_crud_diary_entries(client):
    """Test full CRUD cycle for personal diary entries."""
    # 1. Register & login
    client.post('/register', data={
        'username': 'david',
        'password': 'password123',
        'confirm_password': 'password123'
    })
    client.post('/login', data={
        'username': 'david',
        'password': 'password123'
    })

    # 2. CREATE entry
    create_resp = client.post('/entries/new', data={
        'title': 'My First DevOps Day',
        'content': 'Today I learned Docker, Jenkins, and Flask.',
        'mood': 'Excited'
    }, follow_redirects=True)
    assert create_resp.status_code == 200
    assert b'Diary entry created successfully!' in create_resp.data
    assert b'My First DevOps Day' in create_resp.data

    # 3. READ entry
    view_resp = client.get('/entries/1')
    assert view_resp.status_code == 200
    assert b'My First DevOps Day' in view_resp.data
    assert b'Today I learned Docker, Jenkins, and Flask.' in view_resp.data

    # 4. UPDATE entry
    edit_resp = client.post('/entries/1/edit', data={
        'title': 'My First DevOps Day (Updated)',
        'content': 'Now I also mastered automated CI/CD testing!',
        'mood': 'Productive'
    }, follow_redirects=True)
    assert edit_resp.status_code == 200
    assert b'Diary entry updated successfully!' in edit_resp.data
    assert b'My First DevOps Day (Updated)' in edit_resp.data

    # 5. DELETE entry
    del_resp = client.post('/entries/1/delete', follow_redirects=True)
    assert del_resp.status_code == 200
    assert b'Diary entry deleted successfully' in del_resp.data
    assert b'My First DevOps Day' not in del_resp.data

def test_user_data_isolation(client):
    """Ensure User A cannot view User B's private entries."""
    # Register & create entry as user1
    client.post('/register', data={
        'username': 'user1',
        'password': 'password123',
        'confirm_password': 'password123'
    })
    client.post('/login', data={'username': 'user1', 'password': 'password123'})
    client.post('/entries/new', data={
        'title': 'User1 Secret Note',
        'content': 'This is confidential.',
        'mood': 'Personal'
    })
    client.get('/logout')

    # Register & login as user2
    client.post('/register', data={
        'username': 'user2',
        'password': 'password123',
        'confirm_password': 'password123'
    })
    client.post('/login', data={'username': 'user2', 'password': 'password123'})

    # User 2 tries to view User 1's entry (ID 1)
    unauthorized_resp = client.get('/entries/1', follow_redirects=True)
    assert b'Diary entry not found or unauthorized' in unauthorized_resp.data
    assert b'This is confidential' not in unauthorized_resp.data
