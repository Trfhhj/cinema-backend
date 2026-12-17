
"""add purchase price and currency

Revision ID: c5ec187fbb6f
Revises:
Create Date: 2026-12-15 23:41:23.389948
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c5ec187fbb6f'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Добавляем столбцы, пока разрешая NULL
    op.add_column(
        'licenses',
        sa.Column('price', sa.Float(), nullable=True)
    )

    op.add_column(
        'licenses',
        sa.Column('currency', sa.String(length=3), nullable=True)
    )

    # 2. Заполняем существующие покупки данными из каталога
    # Если фильм уже удалён, используем значения по умолчанию
    op.execute("""
        UPDATE licenses
        SET
            price = COALESCE(
                (SELECT movies.price
                 FROM movies
                 WHERE movies.id = licenses.movie_id),
                0.0
            ),
            currency = COALESCE(
                (SELECT movies.currency
                 FROM movies
                 WHERE movies.id = licenses.movie_id),
                'RUB'
            )
    """)

    # 3. После заполнения запрещаем NULL
    with op.batch_alter_table('licenses') as batch_op:
        batch_op.alter_column(
            'price',
            existing_type=sa.Float(),
            nullable=False
        )
        batch_op.alter_column(
            'currency',
            existing_type=sa.String(length=3),
            nullable=False
        )


def downgrade() -> None:
    with op.batch_alter_table('licenses') as batch_op:
        batch_op.drop_column('currency')
        batch_op.drop_column('price')
