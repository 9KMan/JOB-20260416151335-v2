"""initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-04-18

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'raw_events',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('provider_id', sa.String(100), nullable=False),
        sa.Column('provider_timestamp', sa.DateTime(), nullable=False),
        sa.Column('received_at', sa.DateTime(), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('canonical_entity_id', sa.String(200), nullable=False),
        sa.Column('raw_payload', JSONB(), nullable=False),
        sa.Column('pipeline_version', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_raw_events_entity_time', 'raw_events', ['canonical_entity_id', 'provider_timestamp'])
    op.create_index('idx_raw_events_provider', 'raw_events', ['provider_id', 'event_type'])

    op.create_table(
        'canonical_state',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('canonical_id', sa.String(200), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('current_value', JSONB(), nullable=False),
        sa.Column('authoritative_provider', sa.String(100), nullable=False),
        sa.Column('last_confirmed_ts', sa.DateTime(), nullable=False),
        sa.Column('pipeline_version', sa.Integer(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('canonical_id')
    )
    op.create_index('idx_canonical_state_id', 'canonical_state', ['canonical_id'])

    op.create_table(
        'state_history',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('canonical_id', sa.String(200), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('snapshot_value', JSONB(), nullable=False),
        sa.Column('pipeline_version', sa.Integer(), nullable=False),
        sa.Column('snapshot_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_state_history_id', 'state_history', ['canonical_id'])

    op.create_table(
        'pending_reconciliation',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('canonical_entity_id', sa.String(200), nullable=False),
        sa.Column('provider_id', sa.String(100), nullable=False),
        sa.Column('provider_timestamp', sa.DateTime(), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('raw_payload', JSONB(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('resolved', sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_pending_recon_entity', 'pending_reconciliation', ['canonical_entity_id'])


def downgrade() -> None:
    op.drop_table('pending_reconciliation')
    op.drop_table('state_history')
    op.drop_table('canonical_state')
    op.drop_table('raw_events')