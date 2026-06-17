"""Resize embedding column to 768

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-17 08:58:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop existing HNSW index because it depends on the column dimensions
    op.execute("DROP INDEX IF EXISTS memory_embedding_hnsw_idx")
    
    # Change dimension from 1536 (OpenAI) to 768 (Google text-embedding-004)
    # Using NULL because existing 1536-dim vectors cannot be cast to 768-dim
    op.execute("ALTER TABLE memory_nodes ALTER COLUMN embedding TYPE vector(768) USING NULL")
    
    # Recreate the index
    op.execute(
        "CREATE INDEX memory_embedding_hnsw_idx ON memory_nodes "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS memory_embedding_hnsw_idx")
    op.execute("ALTER TABLE memory_nodes ALTER COLUMN embedding TYPE vector(1536) USING NULL")
    op.execute(
        "CREATE INDEX memory_embedding_hnsw_idx ON memory_nodes "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
