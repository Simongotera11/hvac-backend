from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email
import requests
import os

frontend_bp = Blueprint('frontend', __name__)

# Get API base URL from environment or use default
API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:5000/api/v1')


# ========== FORMS ==========
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])  # ? ADD THIS LINE
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Register')


class AskForm(FlaskForm):
    question = TextAreaField('Ask a Question', validators=[DataRequired()])
    submit = SubmitField('Ask')


# ========== HELPER FUNCTIONS ==========
def get_headers():
    """Get authorization headers with JWT token"""
    token = session.get('access_token')
    if token:
        return {'Authorization': f'Bearer {token}'}
    return {}


def is_authenticated():
    """Check if user is authenticated"""
    return 'access_token' in session


# ========== ROUTES ==========
@frontend_bp.route('/')
def index():
    """Home page - redirect to login or chat"""
    if is_authenticated():
        return redirect(url_for('frontend.chat'))
    return redirect(url_for('frontend.login'))


@frontend_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page"""
    if is_authenticated():
        return redirect(url_for('frontend.chat'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        try:
            response = requests.post(
                f'{API_BASE_URL}/users/',
                json={
                    'email': form.email.data,
                    'password': form.password.data
                }
            )
            
            if response.status_code == 201:
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('frontend.login'))
            else:
                error = response.json().get('error', 'Registration failed')
                flash(error, 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    
    return render_template('register.html', form=form)





# Then in the login route, update the API call:

@frontend_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page"""
    if is_authenticated():
        return redirect(url_for('frontend.chat'))
    
    form = LoginForm()
    if form.validate_on_submit():
        try:
            response = requests.post(
                f'{API_BASE_URL}/auth/login',
                json={
                    'email': form.email.data,
                    'password': form.password.data  # ? ADD THIS LINE
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                session['access_token'] = data['access_token']
                session['user_email'] = form.email.data
                flash('Login successful!', 'success')
                return redirect(url_for('frontend.chat'))
            else:
                flash('Invalid credentials', 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    
    return render_template('login.html', form=form)


@frontend_bp.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('frontend.login'))


@frontend_bp.route('/chat')
def chat():
    """Main chat interface - show all sessions"""
    if not is_authenticated():
        return redirect(url_for('frontend.login'))
    
    try:
        response = requests.get(
            f'{API_BASE_URL}/sessions',
            headers=get_headers()
        )
        
        if response.status_code == 200:
            sessions_data = response.json().get('sessions', [])
        else:
            sessions_data = []
            flash('Could not load sessions', 'warning')
    except Exception as e:
        sessions_data = []
        flash(f'Error loading sessions: {str(e)}', 'danger')
    
    return render_template('chat.html', sessions=sessions_data)


@frontend_bp.route('/chat/new', methods=['GET', 'POST'])
def new_chat():
    """Create new chat session"""
    if not is_authenticated():
        return redirect(url_for('frontend.login'))
    
    form = AskForm()
    if form.validate_on_submit():
        try:
            response = requests.post(
                f'{API_BASE_URL}/ask',
                headers=get_headers(),
                json={'question': form.question.data}
            )
            
            if response.status_code == 200:
                data = response.json()
                session_id = data.get('session_id')
                return redirect(url_for('frontend.view_session', session_id=session_id))
            else:
                flash('Error asking question', 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    
    return render_template('new_chat.html', form=form)


@frontend_bp.route('/chat/<session_id>')
def view_session(session_id):
    """View a specific chat session with all messages"""
    if not is_authenticated():
        return redirect(url_for('frontend.login'))
    
    try:
        response = requests.get(
            f'{API_BASE_URL}/sessions/{session_id}/messages',
            headers=get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            messages = data.get('messages', [])
            session_title = data.get('session_title', 'Chat')
        elif response.status_code == 404:
            flash('Session not found', 'danger')
            return redirect(url_for('frontend.chat'))
        elif response.status_code == 403:
            flash('Unauthorized access', 'danger')
            return redirect(url_for('frontend.chat'))
        else:
            flash('Error loading messages', 'danger')
            return redirect(url_for('frontend.chat'))
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('frontend.chat'))
    
    form = AskForm()
    return render_template('session.html', 
                          session_id=session_id, 
                          session_title=session_title,
                          messages=messages, 
                          form=form)


@frontend_bp.route('/chat/<session_id>/ask', methods=['POST'])
def continue_chat(session_id):
    """Continue an existing chat session"""
    if not is_authenticated():
        return redirect(url_for('frontend.login'))
    
    form = AskForm()
    if form.validate_on_submit():
        try:
            response = requests.post(
                f'{API_BASE_URL}/ask',
                headers=get_headers(),
                json={
                    'question': form.question.data,
                    'session_id': session_id
                }
            )
            
            if response.status_code == 200:
                flash('Question answered!', 'success')
            else:
                flash('Error asking question', 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('frontend.view_session', session_id=session_id))


@frontend_bp.route('/chat/<session_id>/delete', methods=['POST'])
def delete_chat_session(session_id):
    """Delete a chat session"""
    if not is_authenticated():
        return redirect(url_for('frontend.login'))
    
    try:
        response = requests.delete(
            f'{API_BASE_URL}/sessions/{session_id}',
            headers=get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            flash(f'Session "{data.get("session_title", "Chat")}" deleted successfully!', 'success')
        elif response.status_code == 404:
            flash('Session not found', 'danger')
        elif response.status_code == 403:
            flash('Unauthorized to delete this session', 'danger')
        else:
            flash('Error deleting session', 'danger')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('frontend.chat'))