
"""add distance to train stops

Revision ID: b9c58f5bf8bc
Revises: d8938694509b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b9c58f5bf8bc"
down_revision: Union[str, Sequence[str], None] = "d8938694509b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.add_column(
            sa.Column(
                "distance_from_origin_km",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )

        batch_op.create_check_constraint(
            "ck_train_stop_distance_nonnegative",
            "distance_from_origin_km >= 0",
        )


def downgrade() -> None:
    with op.batch_alter_table("train_stops") as batch_op:
        batch_op.drop_constraint(
            "ck_train_stop_distance_nonnegative",
            type_="check",
        )
        batch_op.drop_column("distance_from_origin_km")
