"""add train stop check constraints

Revision ID: 2710a22c93bf
Revises: c3435968fca3
Create Date: 2026-11-29 18:50:41.904619

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '2710a22c93bf'
down_revision: Union[str, Sequence[str], None] = 'c3435968fca3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.create_check_constraint(
            "ck_train_stop_sequence_positive",
            "stop_sequence > 0",
        )

        batch_op.create_check_constraint(
            "ck_train_stop_has_time",
            "arrival_time IS NOT NULL OR departure_time IS NOT NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.drop_constraint(
            "ck_train_stop_has_time",
            type_="check",
        )

        batch_op.drop_constraint(
            "ck_train_stop_sequence_positive",
            type_="check",
        )
