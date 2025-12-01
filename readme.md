# HVAC Backend - RAG-Powered Chat API

A Flask-based backend API for an HVAC knowledge base chatbot using Retrieval-Augmented Generation (RAG) with Azure AI Search and Azure OpenAI.

## Live Demo

**Full Deployed Version:** [https://black-bay-0bcf17d0f.1.azurestaticapps.net](https://black-bay-0bcf17d0f.1.azurestaticapps.net)

> **Note:** The frontend code for the deployed version is in a separate repository. This backend includes an alternative Flask-WTF web interface that can only be used for local development.

---

## Table of Contents

-   [Features](#features)
-   [Tech Stack](#tech-stack)
-   [Architecture](#architecture)
-   [Prerequisites](#prerequisites)
-   [Installation & Setup](#installation--setup)
-   [Running Locally](#running-locally)
-   [Running with Docker](#running-with-docker)
-   [API Documentation](#api-documentation)
-   [Flask-WTF Web Interface](#flask-wtf-web-interface)
-   [Testing](#testing)
-   [Deployment](#deployment)
-   [Project Structure](#project-structure)
-   [Environment Variables](#environment-variables)

---

## Features

-   **RAG-Powered Chat**: Retrieve relevant HVAC documentation and generate contextual answers using Azure OpenAI
-   **User Authentication**: JWT-based authentication system with bcrypt password hashing
-   **Chat Session Management**: Create, view, and manage conversation history
-   **Azure AI Search Integration**: Vector search for finding relevant HVAC documentation
-   **Cost Tracking**: Track token usage and costs for each AI interaction
-   **RESTful API**: Clean REST API endpoints for integration with any frontend
-   **Flask-WTF Interface**: Built-in web interface for local development and testing
-   **PostgreSQL Database**: Persistent storage with Supabase integration
-   **Comprehensive Testing**: Pytest test suite with mocking

---

## Tech Stack

-   **Backend Framework**: Flask 3.x
-   **Database**: PostgreSQL (Supabase) / SQLite (for testing)
-   **Authentication**: JWT (PyJWT) + bcrypt
-   **AI Services**:
    -   Azure AI Search (Vector Search)
    -   Azure OpenAI (GPT-4o-mini)
-   **ORM**: SQLAlchemy with Flask-SQLAlchemy
-   **Migrations**: Flask-Migrate (Alembic)
-   **Web Forms**: Flask-WTF (local development only)
-   **Testing**: Pytest
-   **WSGI Server**: Gunicorn (production)
-   **Containerization**: Docker & Docker Compose

---

## ?? Architecture

```
???????????????         ????????????????         ???????????????????
?   Client    ???????????  Flask API   ??????????? Azure AI Search ?
? (Frontend)  ?         ?   (Backend)  ?         ?  (Vector Store) ?
???????????????         ????????????????         ???????????????????
                               ?
                               ?
                        ????????????????
                        ?  PostgreSQL  ?
                        ?  (Supabase)  ?
                        ????????????????
                               ?
                               ?
                        ????????????????
                        ? Azure OpenAI ?
                        ?  (GPT-4o)    ?
                        ????????????????
```

---

## Prerequisites

-   Python 3.11 or higher (3.13 recommended)
-   PostgreSQL database (Supabase account) or SQLite for testing
-   Azure subscription with:
    -   Azure AI Search service
    -   Azure OpenAI service
-   Docker & Docker Compose (optional, for containerized deployment)

---

## Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Simongotera11/hvac-backend
cd hvac-backend
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the root directory:

```bash
# Application Configuration
SECRET_KEY=your-secret-key-here-change-in-production
ACCESS_TOKEN_MINUTES=30
FRONTEND_URL=http://localhost:3000

# Database Configuration (Supabase)
user=postgres.YOUR_PROJECT_REF
password=your-supabase-password
host=aws-0-us-east-1.pooler.supabase.com
db_port=6543
dbname=postgres

# Azure AI Search Configuration
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_INDEX_NAME=your-index-name
AZURE_SEARCH_API_KEY=your-search-api-key

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-openai-service.openai.azure.com/
AZURE_OPENAI_KEY=your-openai-api-key
AZURE_OPENAI_DEPLOYMENT=your-deployment-name

# API Settings
DEFAULT_TOP_K=3
MAX_CONTEXT_LENGTH=15000
```

---

## Running Locally

### Standard Flask Development Server

```bash
python run.py
```

The API will be available at: `http://localhost:5000`

### Using Gunicorn (Production-like)

```bash
gunicorn --bind 0.0.0.0:5000 --workers 4 run:app
```

---

## Running with Docker

### Option 1: Docker Compose (Recommended)

```bash
# Build and start services
docker-compose up --build

# Run in detached mode
docker-compose up -d

# View logs
docker-compose logs -f web

# Stop services
docker-compose down
```

The application will be available at: `http://localhost:5000`

---

## API Documentation

### Base URL

-   **Local**: `http://localhost:5000/api/v1`
-   **Production**: `https://hvac-backend.azurewebsites.net/api/v1`

---

### Authentication Endpoints

#### Register User

```http
POST /api/v1/users/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (201 Created):**

```json
{
    "id": "uuid-here",
    "email": "user@example.com",
    "created_at": "2025-12-01T10:00:00"
}
```

---

#### Login

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (200 OK):**

```json
{
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 1800
}
```

---

### User Management Endpoints

#### Get User by ID

```http
GET /api/v1/users/{user_id}
```

**Response (200 OK):**

```json
{
    "id": "uuid-here",
    "email": "user@example.com",
    "created_at": "2025-12-01T10:00:00",
    "updated_at": "2025-12-01T10:00:00"
}
```

---

#### Update User

```http
PUT /api/v1/users/{user_id}
Content-Type: application/json

{
  "email": "newemail@example.com",
  "password": "newpassword123"
}
```

**Response (200 OK):**

```json
{
    "id": "uuid-here",
    "email": "newemail@example.com",
    "updated_at": "2025-12-01T11:00:00"
}
```

---

#### Delete User

```http
DELETE /api/v1/users/{user_id}
```

**Response (200 OK):**

```json
{
    "message": "User deleted"
}
```

---

### Chat Endpoints (Requires Authentication)

All chat endpoints require the `Authorization: Bearer <token>` header.

---

#### Ask Question (Create or Continue Chat)

```http
POST /api/v1/ask
Authorization: Bearer <your-jwt-token>
Content-Type: application/json

{
  "question": "What is the role of the Main Base Board (MBB)?",
  "top_k": 6,
  "session_id": "optional-session-uuid"
}
```

**Parameters:**

-   `question` (required): The question to ask
-   `top_k` (optional): Number of documents to retrieve (default: 3, max: 10)
-   `session_id` (optional): UUID of existing session to continue, or omit to create new session

**Response (200 OK):**

```json
{
    "session_id": "uuid-here",
    "question": "What is the role of the Main Base Board (MBB)?",
    "answer": "The Main Base Board (MBB) serves as...",
    "sources": [
        {
            "content": "Document excerpt...",
            "score": 0.95
        }
    ],
    "num_sources": 3,
    "tokens": {
        "prompt_tokens": 1250,
        "completion_tokens": 180,
        "total_tokens": 1430
    },
    "cost_usd": 0.000234,
    "success": true
}
```

---

#### Get All Chat Sessions

```http
GET /api/v1/sessions
Authorization: Bearer <your-jwt-token>
```

**Response (200 OK):**

```json
{
    "sessions": [
        {
            "id": "session-uuid",
            "title": "What is the role of the Main Base Board?",
            "created_at": "2025-12-01T10:00:00",
            "updated_at": "2025-12-01T10:30:00",
            "message_count": 6
        }
    ],
    "total": 1,
    "success": true
}
```

---

#### Get Chat Session Messages

```http
GET /api/v1/sessions/{session_id}/messages
Authorization: Bearer <your-jwt-token>
```

**Response (200 OK):**

```json
{
    "session_id": "session-uuid",
    "session_title": "HVAC Troubleshooting",
    "messages": [
        {
            "id": "message-uuid",
            "role": "user",
            "content": "How do I troubleshoot a furnace?",
            "created_at": "2025-12-01T10:00:00"
        },
        {
            "id": "message-uuid-2",
            "role": "assistant",
            "content": "To troubleshoot a furnace...",
            "created_at": "2025-12-01T10:00:05",
            "token_prompt": 1200,
            "token_completion": 150,
            "token_total": 1350,
            "cost_usd": 0.000215
        }
    ],
    "total": 2,
    "success": true
}
```

---

#### Delete Chat Session

```http
DELETE /api/v1/sessions/{session_id}
Authorization: Bearer <your-jwt-token>
```

**Response (200 OK):**

```json
{
    "message": "Session deleted successfully",
    "session_id": "session-uuid",
    "session_title": "HVAC Troubleshooting",
    "messages_deleted": 6,
    "success": true
}
```

---

### Error Responses

All endpoints return consistent error responses:

```json
{
    "error": "Error message here",
    "success": false
}
```

**Common HTTP Status Codes:**

-   `400 Bad Request`: Invalid request data
-   `401 Unauthorized`: Missing or invalid authentication token
-   `403 Forbidden`: Access denied to resource
-   `404 Not Found`: Resource not found
-   `409 Conflict`: Resource already exists (e.g., duplicate email)
-   `500 Internal Server Error`: Server error

---

## Flask-WTF Web Interface

This backend includes a built-in web interface using Flask-WTF for **local development only**. This interface is **not** part of the production deployment.

### Access the Web Interface

When running locally, navigate to:

```
http://localhost:5000/
```

### Available Web Pages

-   **/** - Homepage (redirects to login or chat)
-   **/register** - User registration page
-   **/login** - User login page
-   **/chat** - View all chat sessions
-   **/chat/new** - Start a new chat
-   **/chat/{session_id}** - View specific chat session
-   **/logout** - Logout

### Features

-   User registration and authentication
-   Create new chat sessions
-   View conversation history
-   Continue existing conversations
-   Delete chat sessions
-   Bootstrap 5 UI with responsive design

### Note

The Flask-WTF interface is **disabled in production** and should only be used for local testing. The production deployment uses a separate React frontend.

---

## Testing

### Run All Tests

```bash
pytest tests/ -v
```

### Run Tests with Coverage

### Run Specific Test File

```bash
pytest tests/test_api.py -v
```

### Test Coverage

The test suite includes:

-   ? User CRUD operations
-   ? Authentication (login, JWT validation)
-   ? Chat session management
-   ? Protected endpoint authorization
-   ? Input validation
-   ? Error handling

---

## Deployment

### Deploy to Azure Web Apps

The project includes a GitHub Actions workflow (`.github/workflows/main_hvac-backend.yml`) for automatic deployment to Azure.

**Steps:**

1. Create an Azure Web App
2. Configure GitHub secrets:
    - `AZUREAPPSERVICE_CLIENTID_*`
    - `AZUREAPPSERVICE_TENANTID_*`
    - `AZUREAPPSERVICE_SUBSCRIPTIONID_*`
3. Push to `main` branch to trigger deployment

### Environment Variables in Production

Set these in Azure Web App Configuration:

```bash
SECRET_KEY=production-secret-key
ACCESS_TOKEN_MINUTES=30
FRONTEND_URL=https://your-frontend-url.com

# Database
user=postgres.YOUR_PROJECT_REF
password=your-supabase-password
host=aws-0-us-east-1.pooler.supabase.com
db_port=6543
dbname=postgres

# Azure credentials
AZURE_SEARCH_ENDPOINT=...
AZURE_SEARCH_INDEX_NAME=...
AZURE_SEARCH_API_KEY=...
AZURE_OPENAI_ENDPOINT=...
AZURE_OPENAI_KEY=...
AZURE_OPENAI_DEPLOYMENT=...
```

---

## Project Structure

```
hvac-backend/
??? .github/
?   ??? workflows/
?       ??? main_hvac-backend.yml    # Azure deployment
?       ??? python_tests.yml         # CI tests
??? app/
?   ??? __init__.py                  # App factory
?   ??? config.py                    # Configuration
?   ??? api/
?   ?   ??? __init__.py
?   ?   ??? routes.py                # Chat API endpoints
?   ?   ??? user.py                  # User CRUD endpoints
?   ?   ??? validators.py            # Request validation
?   ??? frontend/                    # Flask-WTF web interface (local only)
?   ?   ??? __init__.py
?   ?   ??? routes.py                # Web routes
?   ?   ??? templates/               # HTML templates
?   ??? models/
?   ?   ??? __init__.py
?   ?   ??? models.py                # SQLAlchemy models
?   ??? services/
?   ?   ??? __init__.py
?   ?   ??? auth_service.py          # JWT & auth logic
?   ?   ??? openai_service.py        # Azure OpenAI integration
?   ?   ??? search_service.py        # Azure AI Search
?   ??? utils.py/
?       ??? exceptions.py            # Custom exceptions
??? tests/
?   ??? conftest.py                  # Pytest fixtures
?   ??? test_api.py                  # API tests
??? .dockerignore
??? .env                             # Environment variables (not in git)
??? .gitignore
??? Dockerfile
??? docker-compose.yml
??? requirements.txt
??? run.py                           # Application entry point

```

---

## Environment Variables

| Variable                  | Description                       | Required | Default |
| ------------------------- | --------------------------------- | -------- | ------- |
| `SECRET_KEY`              | Flask secret key for sessions/JWT | Yes      | -       |
| `ACCESS_TOKEN_MINUTES`    | JWT token expiration time         | No       | 30      |
| `FRONTEND_URL`            | Frontend URL for CORS             | Yes      | -       |
| `user`                    | Database username                 | Yes      | -       |
| `password`                | Database password                 | Yes      | -       |
| `host`                    | Database host                     | Yes      | -       |
| `db_port`                 | Database port                     | Yes      | -       |
| `dbname`                  | Database name                     | Yes      | -       |
| `AZURE_SEARCH_ENDPOINT`   | Azure AI Search endpoint          | Yes      | -       |
| `AZURE_SEARCH_INDEX_NAME` | Index name                        | Yes      | -       |
| `AZURE_SEARCH_API_KEY`    | Search API key                    | Yes      | -       |
| `AZURE_OPENAI_ENDPOINT`   | Azure OpenAI endpoint             | Yes      | -       |
| `AZURE_OPENAI_KEY`        | OpenAI API key                    | Yes      | -       |
| `AZURE_OPENAI_DEPLOYMENT` | Deployment name                   | Yes      | -       |
| `DEFAULT_TOP_K`           | Default documents to retrieve     | No       | 3       |
| `MAX_CONTEXT_LENGTH`      | Max context length                | No       | 15000   |
| `TESTING`                 | Enable test mode (SQLite)         | No       | False   |

---
