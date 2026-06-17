"""Resize embedding column to 3072

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-17 09:12:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop existing HNSW index because it depends on the column dimensions
    op.execute("DROP INDEX IF EXISTS memory_embedding_hnsw_idx")
    
    # Change dimension from 768 to 3072 (Google gemini-embedding-001)
    # Using NULL because existing vectors cannot be cast
    op.execute("ALTER TABLE memory_nodes ALTER COLUMN embedding TYPE vector(3072) USING NULL")
    
    # HNSW index cannot be created for > 2000 dimensions in pgvector.
    # We will rely on exact KNN search (sequential scan) which is fast enough for per-user memory nodes.


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS memory_embedding_hnsw_idx")
    op.execute("ALTER TABLE memory_nodes ALTER COLUMN embedding TYPE vector(768) USING NULL")
    op.execute(
        "CREATE INDEX memory_embedding_hnsw_idx ON memory_nodes "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
