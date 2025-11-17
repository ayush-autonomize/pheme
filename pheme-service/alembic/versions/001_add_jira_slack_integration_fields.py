"""Add JIRA and Slack integration fields

Revision ID: 001
Revises: 
Create Date: 2024-01-26 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add JIRA integration and enhanced Slack fields"""
    
    # Add JIRA integration fields to support_tickets
    op.add_column('support_tickets', 
        sa.Column('jira_issue_key', sa.String(50), nullable=True))
    op.add_column('support_tickets',
        sa.Column('jira_issue_id', sa.String(50), nullable=True))
    op.add_column('support_tickets',
        sa.Column('jira_project_key', sa.String(20), nullable=True))
    op.add_column('support_tickets',
        sa.Column('last_jira_sync_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('support_tickets',
        sa.Column('sync_status', sa.String(20), server_default='pending', nullable=True))
    
    # Add index for JIRA issue key
    op.create_index('idx_tickets_jira_key', 'support_tickets', ['jira_issue_key'])
    
    # Add Slack timestamp to conversations for deduplication
    op.add_column('ticket_conversations',
        sa.Column('slack_ts', sa.String(50), nullable=True))
    op.create_index('idx_conversations_slack_ts', 'ticket_conversations', ['slack_ts'])
    
    # Create integration_mappings table
    op.create_table('integration_mappings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pheme_ticket_id', sa.Integer(), nullable=False),
        sa.Column('jira_issue_key', sa.String(50), nullable=False),
        sa.Column('jira_issue_id', sa.String(50), nullable=False),
        sa.Column('field_mappings', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['pheme_ticket_id'], ['support_tickets.id'], ),
        sa.UniqueConstraint('pheme_ticket_id')
    )
    op.create_index('idx_integration_jira_key', 'integration_mappings', ['jira_issue_key'])
    
    # Create sync_events audit table
    op.create_table('sync_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('operation', sa.String(20), nullable=False),
        sa.Column('source_system', sa.String(20), nullable=False),
        sa.Column('target_system', sa.String(20), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_sync_entity', 'sync_events', ['entity_type', 'entity_id'])
    op.create_index('idx_sync_status', 'sync_events', ['status', 'created_at'])
    
    # Add performance indexes
    op.create_index('idx_tickets_status', 'support_tickets', ['status'])
    op.create_index('idx_tickets_priority', 'support_tickets', ['priority'])
    op.create_index('idx_tickets_assignee', 'support_tickets', ['assignee_id'])
    op.create_index('idx_tickets_created_at', 'support_tickets', ['created_at'])
    op.create_index('idx_rotation_dates', 'rotation_assignments', ['start_date', 'end_date'])
    op.create_index('idx_conversations_ticket', 'ticket_conversations', ['ticket_id'])


def downgrade() -> None:
    """Remove JIRA integration and enhanced Slack fields"""
    
    # Drop indexes
    op.drop_index('idx_conversations_ticket', 'ticket_conversations')
    op.drop_index('idx_rotation_dates', 'rotation_assignments')
    op.drop_index('idx_tickets_created_at', 'support_tickets')
    op.drop_index('idx_tickets_assignee', 'support_tickets')
    op.drop_index('idx_tickets_priority', 'support_tickets')
    op.drop_index('idx_tickets_status', 'support_tickets')
    op.drop_index('idx_sync_status', 'sync_events')
    op.drop_index('idx_sync_entity', 'sync_events')
    
    # Drop tables
    op.drop_table('sync_events')
    op.drop_index('idx_integration_jira_key', 'integration_mappings')
    op.drop_table('integration_mappings')
    
    # Remove columns
    op.drop_index('idx_conversations_slack_ts', 'ticket_conversations')
    op.drop_column('ticket_conversations', 'slack_ts')
    
    op.drop_index('idx_tickets_jira_key', 'support_tickets')
    op.drop_column('support_tickets', 'sync_status')
    op.drop_column('support_tickets', 'last_jira_sync_at')
    op.drop_column('support_tickets', 'jira_project_key')
    op.drop_column('support_tickets', 'jira_issue_id')
    op.drop_column('support_tickets', 'jira_issue_key')