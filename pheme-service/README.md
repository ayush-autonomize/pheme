# Pheme Service - AI-Enhanced Platform Engineering Support System

## 🚀 Overview

Pheme is an intelligent support system that integrates Slack, JIRA, and AI capabilities to streamline platform engineering support. Built with FastAPI, it features:

- 🤖 **AI Chatbot** with RAG (Retrieval-Augmented Generation)
- 🔄 **Bidirectional JIRA Integration** with real-time sync
- 💬 **Slack Integration** with rich modals and thread monitoring
- ⏰ **SLA Management** with automatic alerts
- 📊 **Analytics & Metrics** tracking
- 🔌 **WebSocket Chat Interface** for real-time communication

## 📋 Prerequisites

- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Node.js 16+ (for frontend development)
- Docker & Docker Compose (optional)

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd pheme/pheme-service
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For development
```

### 4. Environment Configuration

Copy the example environment file and configure:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost/pheme_db
SYNC_DATABASE_URL=postgresql://user:password@localhost/pheme_db

# Redis
REDIS_URL=redis://localhost:6379/0

# JIRA Integration
JIRA_SERVER_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-jira-api-token
JIRA_PROJECT_KEY=PROJ
JIRA_EPIC_FIELD=customfield_10001

# Slack Integration
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
SLACK_SIGNING_SECRET=your-signing-secret
SLACK_SUPPORT_CHANNEL=#platform-support

# Keycloak (Authentication)
KEYCLOAK_SERVER_URL=https://keycloak.your-domain.com
KEYCLOAK_REALM=your-realm
KEYCLOAK_CLIENT_ID=pheme-service
KEYCLOAK_CLIENT_SECRET=your-client-secret

# AI Configuration (Optional)
OPENAI_API_KEY=sk-your-api-key  # For GPT models
ANTHROPIC_API_KEY=sk-ant-your-key  # For Claude models

# Application Settings
API_V1_STR=/api/v1
PROJECT_NAME=Pheme Service
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]
SECRET_KEY=your-secret-key-change-this-in-production

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 5. Database Setup

#### Create Database

```bash
# Using PostgreSQL
createdb pheme_db

# Or using Docker
docker run -d \
  --name pheme-postgres \
  -e POSTGRES_USER=pheme \
  -e POSTGRES_PASSWORD=pheme123 \
  -e POSTGRES_DB=pheme_db \
  -p 5432:5432 \
  postgres:14-alpine
```

#### Initialize Alembic

```bash
# Initialize Alembic (if not already done)
alembic init alembic

# Run migrations
alembic upgrade head
```

### 6. Start Redis

```bash
# Using local Redis
redis-server

# Or using Docker
docker run -d \
  --name pheme-redis \
  -p 6379:6379 \
  redis:7-alpine
```

## 🚀 Running the Application

### Development Mode

```bash
# Start the FastAPI application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# In separate terminals:

# Start Celery worker
celery -A app.tasks.celery_app worker --loglevel=info

# Start Celery beat (for scheduled tasks)
celery -A app.tasks.celery_app beat --loglevel=info

# Start Flower (Celery monitoring) - Optional
celery -A app.tasks.celery_app flower
```

### Production Mode

```bash
# Using Gunicorn with Uvicorn workers
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Using Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Start in detached mode
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 🧪 Testing

### Run All Tests

```bash
# Run all tests with coverage
pytest --cov=app --cov-report=html --cov-report=term

# Run specific test categories
pytest tests/unit/           # Unit tests only
pytest tests/integration/    # Integration tests only

# Run with verbose output
pytest -xvs

# Run parallel tests
pytest -n auto
```

### Test Coverage Report

```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html

# Open coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

## 📡 API Documentation

Once the application is running, you can access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Chat Interface**: http://localhost:8000/static/chat.html

## 🎯 Features & Usage

### 1. AI Chatbot

Access the chat interface at `http://localhost:8000/static/chat.html`

**Available Commands:**
- `/help` - Show help message
- `/clear` - Clear conversation history
- `/export` - Export conversation as JSON
- `/tools` - List available AI tools

**Example Interactions:**
```
User: Create a ticket for database connection issues
Bot: I'll create a support ticket for you...

User: How do I scale Genesis platform?
Bot: Based on our documentation, to scale Genesis...

User: Find similar tickets about API errors
Bot: I found these similar tickets...
```

### 2. Slack Integration

**Slash Commands:**
- `/pheme create` - Open ticket creation modal
- `/pheme search [query]` - Search tickets
- `/pheme status [ticket-number]` - Check ticket status

**Event Handlers:**
- Automatically creates tickets from messages containing keywords
- Monitors threads for status updates
- Sends notifications for SLA warnings

### 3. JIRA Integration

**Automatic Sync:**
- New tickets → JIRA issues
- JIRA updates → Pheme tickets
- Comments sync bidirectionally
- Attachments sync

**Webhook Configuration:**

Add this webhook URL in JIRA:
```
https://your-domain.com/api/v1/jira/webhook
```

### 4. SLA Management

**Priority SLAs:**
- P0 (Critical): 1 hour
- P1 (High): 4 hours
- P2 (Normal): 24 hours
- P3 (Low): 72 hours

**Automatic Actions:**
- Warning notifications at 50% SLA
- Escalation at 80% SLA
- Breach alerts

## 🔧 Configuration

### Database Migrations

```bash
# Create a new migration
alembic revision -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# View migration history
alembic history
```

### Celery Beat Schedule

Edit `app/tasks/celery_app.py` to modify scheduled tasks:

```python
beat_schedule = {
    'sync-tickets': {
        'task': 'app.tasks.sync_tasks.sync_all_tickets',
        'schedule': 60.0,  # Every minute
    },
    'check-sla': {
        'task': 'app.tasks.monitoring_tasks.check_sla_compliance',
        'schedule': 900.0,  # Every 15 minutes
    },
    # Add more scheduled tasks here
}
```

## 📊 Monitoring

### Metrics Endpoint

Access Prometheus metrics at: `http://localhost:8000/metrics`

### Health Check

```bash
curl http://localhost:8000/health
```

### Flower (Celery Monitoring)

Access Flower UI at: `http://localhost:5555`

## 🔒 Security

### Authentication

Pheme uses Keycloak for authentication. Configure your Keycloak realm and client settings in the `.env` file.

### API Authentication

Include the JWT token in the Authorization header:

```bash
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  http://localhost:8000/api/v1/tickets
```

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check PostgreSQL is running
   pg_isready -h localhost -p 5432
   
   # Check connection string
   echo $DATABASE_URL
   ```

2. **Redis Connection Error**
   ```bash
   # Check Redis is running
   redis-cli ping
   ```

3. **JIRA Sync Not Working**
   - Verify API token is valid
   - Check project key exists
   - Ensure user has permissions

4. **Slack Events Not Received**
   - Verify event subscriptions are configured
   - Check signing secret is correct
   - Ensure bot has necessary scopes

### Logs

```bash
# View application logs
tail -f logs/pheme.log

# View Celery logs
tail -f logs/celery_worker.log
tail -f logs/celery_beat.log

# Docker logs
docker-compose logs -f pheme-service
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Write tests first (TDD approach)
4. Implement your feature
5. Ensure all tests pass (`pytest`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Guidelines

- Follow TDD: Write tests first, then implementation
- Maintain minimum 80% test coverage
- Use type hints for all functions
- Follow PEP 8 style guide
- Document all API endpoints
- Add docstrings to all classes and functions

## 📝 License

This project is proprietary and confidential.

## 👥 Team

- Platform Engineering Team
- DevOps Team
- AI/ML Team

## 📞 Support

For issues or questions:
- Create a ticket in Pheme
- Slack: #platform-support
- Email: platform-team@company.com

---

Built with ❤️ using Test-Driven Development (TDD)