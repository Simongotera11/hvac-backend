# HVAC Backend - RAG-Powered Chat API

A Flask-based backend API for an HVAC knowledge base chatbot using Retrieval-Augmented Generation (RAG) with Azure AI Search and Azure OpenAI.

## Live Demo
- Watch demo video here:  [https://drive.google.com/file/d/1VUoZFCOVhkzJWhiTYAOpbS3nLUMXYYHv/view?usp=sharing](https://drive.google.com/file/d/1VUoZFCOVhkzJWhiTYAOpbS3nLUMXYYHv/view?usp=sharing)


** React Frontend Repository:** [https://github.com/Simongotera11/hvac-chatbot-frontend](https://github.com/Simongotera11/hvac-chatbot-frontend)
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
-   **PostgreSQL Database**: Persistent storage with Supabase integration
-   **Comprehensive Testing**: Pytest test suite with mocking

---

## Tech Stack

-   **Backend Framework**: Flask 3.x
-   **Database**: local PostgreSQL for development, Supabase PostgreSQL for production, SQLite for tests
-   **Authentication**: JWT (PyJWT) + bcrypt
-   **AI Services**:
    -   Azure AI Search (Vector Search)
    -   Azure OpenAI (gpt-5.4-mini)
-   **ORM**: SQLAlchemy with Flask-SQLAlchemy
-   **Migrations**: Flask-Migrate (Alembic)
-   **Testing**: Pytest
-   **WSGI Server**: Gunicorn (production)
-   **Containerization**: Docker & Docker Compose

---

## Architecture

![](Flowchart.png)

# Database Schema

![](orm_diagram.png)

## Prerequisites

-   Python 3.11 or higher (3.13 recommended)
-   PostgreSQL for local development (provided by Docker Compose)
-   Azure subscription with:
    -   Azure AI Search service
    -   Azure OpenAI service
-   Docker with Compose 2.24 or newer for the containerized setup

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

# Local database defaults work without any Supabase credentials.
# If port 5432 is busy, uncomment this line.
# LOCAL_DB_PORT=5433

# Azure AI Search Configuration
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_INDEX_NAME=your-index-name
AZURE_SEARCH_API_KEY=your-search-api-key

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-openai-service.openai.azure.com/
AZURE_OPENAI_KEY=your-openai-api-key
AZURE_GPT54_MINI_DEPLOYMENT=gpt-5.4-mini

# API Settings
DEFAULT_TOP_K=3
MAX_CONTEXT_LENGTH=15000
```

---

### Inspect local search results

Set `SEARCH_DIAGNOSTICS=true` in the backend `.env`, apply it with `docker compose up -d --build web`, and run `docker compose logs -f web` while asking a question. Each search logs a bounded query preview, result count, and the selected passages with their document ranks, Azure scores, text fields, character offsets, lengths, and previews. The backend ranks overlapping excerpts from across the retrieved manuals before applying the model context limit. Diagnostics are off by default.

### Private PDF citations

Search index `hvac-manual-pages-v1` stores the PDF text, physical page number, and source blob path for each section. Its hourly PDF-only indexer uses the existing `hvac-data` data source. The reproducible resource definitions are in `scripts/configure_page_index.py`. Set `AZURE_SEARCH_INDEX_NAME=hvac-manual-pages-v1` after the first successful indexing run. Upload manuals to the `hvac` container of `chatbothvac`; no filename registration is required.

Flask stores the excerpt, blob name, and page with the answer in `chat_message_evidence`. On each click it checks chat ownership and issues a 10-minute HTTPS read-only user delegation SAS scoped to that PDF. Signed URLs are excluded from stored chat history. Run `flask --app run create-tables` before deploying against an existing database.

Give the App Service managed identity **Storage Blob Data Reader** on the manual container and **Storage Blob Delegator** on the storage account. Locally, set `AZURE_TENANT_ID` to the Directory (tenant) ID of the subscription that owns the storage account, then use an Azure development identity with the same roles. `docker compose run --rm --no-deps web python -m app.services.private_pdfs` signs in using Microsoft's device flow. Its developer token cache lives in the local Docker volume `pdf_dev_identity`. Production uses the Azure Identity SDK credential chain. For another storage account or container set `AZURE_PDF_STORAGE_ACCOUNT` and `AZURE_PDF_CONTAINER` on the backend.

### Follow-up questions

Send the returned `session_id` with each follow-up to continue the same chat, including after reopening it. The backend reads up to 12 previous messages from that session, using up to 1,500 characters per message. It adds short excerpts from the last exchange to the manual search and sends the recent messages in order with the retrieved passages to Azure OpenAI. Omit `session_id` to start a fresh chat.

### Azure model and chat costs

Deploy `gpt-5.4-mini` in Azure Foundry. If you chose a custom deployment name, set `AZURE_GPT54_MINI_DEPLOYMENT` to that name. This replaces the old `AZURE_OPENAI_DEPLOYMENT` setting. Supply the resource root URL in `AZURE_OPENAI_ENDPOINT`. The backend adds `/openai/v1/`.

The ask endpoint returns the estimated model cost for the reply in `cost_usd`. The session list and message history return `total_cost_usd`, the sum of stored reply estimates rounded per reply to six decimal places. Historical replies retain their recorded costs. Replies served without calling Azure OpenAI add zero.

Default USD estimates per million tokens use $0.75 for uncached input, $0.075 for cached input, and $4.50 for output. Set `AZURE_INPUT_USD_PER_MILLION`, `AZURE_CACHED_INPUT_USD_PER_MILLION`, and `AZURE_OUTPUT_USD_PER_MILLION` to your Azure deployment's rates. Estimates cover model inference only. [Model reference pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini) · [Azure pricing by deployment](https://azure.microsoft.com/en-us/pricing/details/azure-openai/)

## Running Locally

### Standard Flask Development Server

Start PostgreSQL on your machine, initialize the local tables, and run Flask from your virtual environment:

```bash
docker compose up -d --wait db
python -m flask --app run create-tables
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
docker compose up --build

# Run in detached mode
docker compose up -d

# View logs
docker compose logs -f web

# Stop services
docker compose down
```

Compose creates the local tables at startup. Chat history persists in the `postgres_data` volume across restarts and `docker compose down`. The host app uses `127.0.0.1`; the container uses the `db` service. Both use the same local database.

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
    "cost_usd": 0.001748,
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
            "cost_usd": 0.001575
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

## Testing

### Run All Tests

```bash
pytest tests/ -v
```

### Run Tests with Coverage

```bash
pytest tests/ --cov=app
```

### Run Specific Test File

```bash
pytest tests/test_auth.py -v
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

# Supabase PostgreSQL (Azure App Service also selects production automatically)
APP_ENV=production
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
AZURE_GPT54_MINI_DEPLOYMENT=gpt-5.4-mini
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
?   ??? models/
?   ?   ??? __init__.py
?   ?   ??? models.py                # SQLAlchemy models
?   ??? services/
?   ?   ??? __init__.py
?   ?   ??? auth_service.py          # JWT & auth logic
?   ?   ??? openai_service.py        # Azure OpenAI integration
?   ?   ??? search_service.py        # Azure AI Search
?   ?   ??? passages.py              # Rank indexed manual passages
?   ?   ??? private_pdfs.py          # Sign private PDF links
??? tests/
?   ??? conftest.py                  # Pytest fixtures
?   ??? test_users.py
?   ??? test_auth.py
?   ??? test_sessions.py
?   ??? test_chat.py
?   ??? test_database_config.py
?   ??? test_openai_service.py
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
| `user`                    | Database username                 | Production | -       |
| `password`                | Database password                 | Production | -       |
| `host`                    | Database host                     | Production | -       |
| `db_port`                 | Database port                     | Production | -       |
| `dbname`                  | Database name                     | Production | -       |
| `AZURE_SEARCH_ENDPOINT`   | Azure AI Search endpoint          | Yes      | -       |
| `AZURE_SEARCH_INDEX_NAME` | Index name                        | Yes      | -       |
| `AZURE_SEARCH_API_KEY`    | Search API key                    | Yes      | -       |
| `AZURE_OPENAI_ENDPOINT`   | Azure OpenAI endpoint             | Yes      | -       |
| `AZURE_OPENAI_KEY`        | OpenAI API key                    | Yes      | -       |
| `AZURE_GPT54_MINI_DEPLOYMENT` | Azure deployment name for GPT-5.4 mini | No | gpt-5.4-mini |
| `DEFAULT_TOP_K`           | Default documents to retrieve     | No       | 3       |
| `MAX_CONTEXT_LENGTH`      | Max context length                | No       | 15000   |
| `TESTING`                 | Enable test mode (SQLite)         | No       | False   |

---
