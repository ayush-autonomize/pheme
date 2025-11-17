"""
Celery configuration and app initialization
"""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

# Initialize Celery app
celery_app = Celery(
    'pheme',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        'app.tasks.sync_tasks',
        'app.tasks.notification_tasks',
        'app.tasks.monitoring_tasks'
    ]
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=3600,
)

# Configure task routing
celery_app.conf.task_routes = {
    'app.tasks.sync_tasks.*': {'queue': 'sync'},
    'app.tasks.notification_tasks.*': {'queue': 'notifications'},
    'app.tasks.monitoring_tasks.*': {'queue': 'monitoring'}
}

# Configure periodic tasks (beat schedule)
celery_app.conf.beat_schedule = {
    'sync-tickets': {
        'task': 'app.tasks.sync_tasks.sync_all_tickets',
        'schedule': 60.0,  # Every minute
        'options': {'queue': 'sync'}
    },
    'sync-jira-updates': {
        'task': 'app.tasks.sync_tasks.sync_jira_updates',
        'schedule': 120.0,  # Every 2 minutes
        'options': {'queue': 'sync'}
    },
    'monitor-threads': {
        'task': 'app.tasks.monitoring_tasks.monitor_slack_threads',
        'schedule': 300.0,  # Every 5 minutes
        'options': {'queue': 'monitoring'}
    },
    'check-sla': {
        'task': 'app.tasks.monitoring_tasks.check_sla_compliance',
        'schedule': 900.0,  # Every 15 minutes
        'options': {'queue': 'monitoring'}
    },
    'process-notifications': {
        'task': 'app.tasks.notification_tasks.process_notification_queue',
        'schedule': 30.0,  # Every 30 seconds
        'options': {'queue': 'notifications'}
    },
    'calculate-metrics': {
        'task': 'app.tasks.monitoring_tasks.calculate_daily_metrics',
        'schedule': 86400.0,  # Daily (24 hours)
        'options': {'queue': 'monitoring'}
    }
}

# Task retry configuration
celery_app.conf.task_annotations = {
    'app.tasks.sync_tasks.sync_ticket_to_jira': {
        'rate_limit': '10/m',
        'max_retries': 3,
        'default_retry_delay': 60
    },
    'app.tasks.notification_tasks.send_slack_notification': {
        'rate_limit': '30/m',
        'max_retries': 3,
        'default_retry_delay': 30
    }
}