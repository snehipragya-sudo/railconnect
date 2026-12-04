
"""add day offsets to train stops

Revision ID: 99324e051fdc
Revises: 62c5c21a36d6
Create Date: 2026-12-02 15:10:37.544274

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "99324e051fdc"
down_revision: Union[str, Sequence[str], None] = "62c5c21a36d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.add_column(
            sa.Column(
                "arrival_day_offset",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "departure_day_offset",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )

        batch_op.create_check_constraint(
            "ck_train_stop_arrival_day_offset_nonnegative",
            "arrival_day_offset >= 0",
        )
        batch_op.create_check_constraint(
            "ck_train_stop_departure_day_offset_nonnegative",
            "departure_day_offset >= 0",
        )


def downgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.drop_constraint(
            "ck_train_stop_departure_day_offset_nonnegative",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_train_stop_arrival_day_offset_nonnegative",
            type_="check",
        )
        batch_op.drop_column("departure_day_offset")
        batch_op.drop_column("arrival_day_offset")
