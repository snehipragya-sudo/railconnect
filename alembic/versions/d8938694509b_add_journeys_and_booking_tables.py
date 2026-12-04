
"""add journeys and booking tables

Revision ID: d8938694509b
Revises: 07eb0a6b1edd
Create Date: 2026-11-30 12:22:26.273563
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = "d8938694509b"
down_revision: Union[str, Sequence[str], None] = "07eb0a6b1edd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create journey, booking and journey seat tables."""

    op.create_table(
        "journeys",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("train_id", sa.Integer(), nullable=False),
        sa.Column("journey_date", sa.Date(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("SCHEDULED", "CANCELLED", name="journeystatus"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["train_id"], ["trains.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "train_id",
            "journey_date",
            name="uq_train_journey_date",
        ),
    )

    with op.batch_alter_table("journeys", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_journeys_train_id"),
            ["train_id"],
            unique=False,
        )

    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "pnr",
            sqlmodel.sql.sqltypes.AutoString(length=10),
            nullable=False,
        ),
        sa.Column("passenger_id", sa.Integer(), nullable=False),
        sa.Column("journey_id", sa.Integer(), nullable=False),
        sa.Column("source_station_id", sa.Integer(), nullable=False),
        sa.Column("destination_station_id", sa.Integer(), nullable=False),
        sa.Column("source_sequence", sa.Integer(), nullable=False),
        sa.Column("destination_sequence", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("CONFIRMED", "CANCELLED", name="bookingstatus"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sqlmodel.sql.sqltypes.UTCDateTime(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source_sequence < destination_sequence",
            name="ck_booking_valid_route",
        ),
        sa.ForeignKeyConstraint(["destination_station_id"], ["stations.id"]),
        sa.ForeignKeyConstraint(["journey_id"], ["journeys.id"]),
        sa.ForeignKeyConstraint(["passenger_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["source_station_id"], ["stations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table("bookings", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_bookings_journey_id"),
            ["journey_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_bookings_passenger_id"),
            ["passenger_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_bookings_pnr"),
            ["pnr"],
            unique=True,
        )

    op.create_table(
        "journey_seats",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("journey_id", sa.Integer(), nullable=False),
        sa.Column("booking_id", sa.Integer(), nullable=False),
        sa.Column("seat_id", sa.Integer(), nullable=False),
        sa.Column("start_sequence", sa.Integer(), nullable=False),
        sa.Column("end_sequence", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("BOOKED", "CANCELLED", name="journeyseatstatus"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "start_sequence < end_sequence",
            name="ck_journey_seat_valid_segment",
        ),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"]),
        sa.ForeignKeyConstraint(["journey_id"], ["journeys.id"]),
        sa.ForeignKeyConstraint(["seat_id"], ["seats.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table("journey_seats", schema=None) as batch_op:
        batch_op.create_index(
            "ix_journey_seat_lookup",
            ["journey_id", "seat_id", "status"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_journey_seats_booking_id"),
            ["booking_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_journey_seats_journey_id"),
            ["journey_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_journey_seats_seat_id"),
            ["seat_id"],
            unique=False,
        )

    # Prevent overlapping active reservations for the same seat and journey.
    op.execute("""
        CREATE TRIGGER prevent_overlapping_journey_seats_insert
        BEFORE INSERT ON journey_seats
        WHEN NEW.status = 'BOOKED'
        AND EXISTS (
            SELECT 1
            FROM journey_seats existing
            WHERE existing.journey_id = NEW.journey_id
              AND existing.seat_id = NEW.seat_id
              AND existing.status = 'BOOKED'
              AND NEW.start_sequence < existing.end_sequence
              AND existing.start_sequence < NEW.end_sequence
        )
        BEGIN
            SELECT RAISE(
                ABORT,
                'Seat already booked for overlapping journey segment'
            );
        END;
    """)

    op.execute("""
        CREATE TRIGGER prevent_overlapping_journey_seats_update
        BEFORE UPDATE ON journey_seats
        WHEN NEW.status = 'BOOKED'
        AND EXISTS (
            SELECT 1
            FROM journey_seats existing
            WHERE existing.journey_id = NEW.journey_id
              AND existing.seat_id = NEW.seat_id
              AND existing.status = 'BOOKED'
              AND existing.id != NEW.id
              AND NEW.start_sequence < existing.end_sequence
              AND existing.start_sequence < NEW.end_sequence
        )
        BEGIN
            SELECT RAISE(
                ABORT,
                'Seat already booked for overlapping journey segment'
            );
        END;
    """)


def downgrade() -> None:
    """Remove triggers and booking-related tables."""

    op.execute(
        "DROP TRIGGER IF EXISTS prevent_overlapping_journey_seats_update"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS prevent_overlapping_journey_seats_insert"
    )

    with op.batch_alter_table("journey_seats", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_journey_seats_seat_id"))
        batch_op.drop_index(batch_op.f("ix_journey_seats_journey_id"))
        batch_op.drop_index(batch_op.f("ix_journey_seats_booking_id"))
        batch_op.drop_index("ix_journey_seat_lookup")

    op.drop_table("journey_seats")

    with op.batch_alter_table("bookings", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_bookings_pnr"))
        batch_op.drop_index(batch_op.f("ix_bookings_passenger_id"))
        batch_op.drop_index(batch_op.f("ix_bookings_journey_id"))

    op.drop_table("bookings")

    with op.batch_alter_table("journeys", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_journeys_train_id"))

    op.drop_table("journeys")
