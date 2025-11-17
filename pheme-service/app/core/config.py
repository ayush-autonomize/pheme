from pydantic_settings import BaseSettings
from typing import List, Any, Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "Pheme Service"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = "postgresql://pheme:pheme@localhost:5432/pheme"
    SYNC_DATABASE_URL: str = "postgresql://pheme:pheme@localhost:5432/pheme"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 1800
    CELERY_ACCEPT_CONTENT: List[str] = ["json"]
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_TIMEZONE: str = "UTC"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3001",
        "http://localhost:5173",
        "http://localhost:8080"
    ]
    
    # JWT Settings
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_SECRET_KEY: str = "jwt-secret-key-change-this"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 10080
    
    # Keycloak
    KEYCLOAK_SERVER_URL: str = "https://auth-dev.autonomize.ai"
    KEYCLOAK_REALM: str = "genesis"
    KEYCLOAK_CLIENT_ID: str = "pheme-service"
    KEYCLOAK_CLIENT_SECRET: Optional[str] = None
    KEYCLOAK_ADMIN_USERNAME: str = "admin"
    KEYCLOAK_ADMIN_PASSWORD: str = "admin-password"
    
    # Jira Integration
    JIRA_SERVER_URL: str = "https://your-company.atlassian.net"
    JIRA_EMAIL: str = "your-service-account@company.com"
    JIRA_API_TOKEN: str = "your-jira-api-token-here"
    JIRA_PROJECT_KEY: str = "PROJ"
    JIRA_DEFAULT_ISSUE_TYPE: str = "Task"
    JIRA_EPIC_FIELD: str = "customfield_10001"
    JIRA_EPIC_NAME_FIELD: str = "customfield_10002"
    JIRA_EPIC_LINK_FIELD: str = "customfield_10003"
    
    # Slack
    SLACK_BOT_TOKEN: Optional[str] = None
    SLACK_SIGNING_SECRET: Optional[str] = None
    SLACK_SUPPORT_CHANNEL: str = "#platform-support"
    SLACK_APP_TOKEN: str = "xapp-your-slack-app-token"
    SLACK_URGENT_CHANNEL: str = "#platform-urgent"
    SLACK_NOTIFICATION_ENABLED: bool = True
    
    # AI/LLM Settings
    OPENAI_API_KEY: str = "sk-your-openai-api-key"
    OPENAI_MODEL: str = "gpt-4"
    OPENAI_TEMPERATURE: float = 0.7
    OPENAI_MAX_TOKENS: int = 2000
    
    ANTHROPIC_API_KEY: str = "sk-ant-your-anthropic-api-key"
    ANTHROPIC_MODEL: str = "claude-3-opus-20240229"
    ANTHROPIC_MAX_TOKENS: int = 2000
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama2"
    
    # Vector Store (Qdrant)
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION: str = "pheme_knowledge"
    QDRANT_USE_GRPC: bool = True
    
    # Embeddings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SPARSE_MODEL: str = "Qdrant/bm25"
    EMBEDDING_DIMENSION: int = 384
    USE_GPU_FOR_EMBEDDINGS: bool = False
    
    # Knowledge Base
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    MAX_CONTEXT_LENGTH: int = 4096
    SEARCH_TOP_K: int = 10
    HYBRID_SEARCH_ALPHA: float = 0.7
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = True
    PROMETHEUS_PORT: int = 9090
    
    # Email/SMTP
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "your-email@gmail.com"
    SMTP_PASSWORD: str = "your-app-password"
    SMTP_FROM: str = "noreply@your-domain.com"
    SMTP_TLS: bool = True
    
    # SLA Settings
    DEFAULT_SLA_P0_MINUTES: int = 60  # 1 hour
    DEFAULT_SLA_P1_MINUTES: int = 240  # 4 hours
    DEFAULT_SLA_P2_MINUTES: int = 1440  # 24 hours
    DEFAULT_SLA_P3_MINUTES: int = 4320  # 72 hours
    SLA_P0_HOURS: int = 1
    SLA_P1_HOURS: int = 4
    SLA_P2_HOURS: int = 24
    SLA_P3_HOURS: int = 72
    SLA_WARNING_THRESHOLD: float = 0.5
    SLA_ESCALATION_THRESHOLD: float = 0.8
    
    # Feature Flags
    ENABLE_AI_CHATBOT: bool = True
    ENABLE_JIRA_SYNC: bool = True
    ENABLE_SLACK_INTEGRATION: bool = True
    ENABLE_SLA_MONITORING: bool = True
    ENABLE_AUTO_ASSIGNMENT: bool = True
    ENABLE_KNOWLEDGE_BASE: bool = True
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_TICKETS: str = "10/minute"
    RATE_LIMIT_CHAT: str = "30/minute"
    
    # Storage
    STORAGE_BACKEND: str = "local"
    STORAGE_LOCAL_PATH: str = "/app/uploads"
    
    # AWS S3
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: str = "pheme-attachments"
    AWS_REGION: str = "us-east-1"
    
    # Azure Storage
    AZURE_STORAGE_CONNECTION_STRING: Optional[str] = None
    AZURE_CONTAINER_NAME: str = "pheme-attachments"
    
    # Google Cloud Storage
    GCS_BUCKET: str = "pheme-attachments"
    GCS_CREDENTIALS_PATH: Optional[str] = None
    
    # Session Management
    SESSION_SECRET_KEY: str = "another-secret-key-for-sessions"
    SESSION_EXPIRE_MINUTES: int = 1440
    
    # Webhooks
    WEBHOOK_SECRET: str = "your-webhook-secret"
    JIRA_WEBHOOK_PATH: str = "/api/v1/webhooks/jira"
    SLACK_WEBHOOK_PATH: str = "/api/v1/webhooks/slack"
    
    # Server Settings
    RELOAD: bool = True
    WORKERS: int = 1
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields instead of raising errors


settings = Settings()