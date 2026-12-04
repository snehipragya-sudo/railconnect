from sqlalchemy import text


def test_journey_seat_overlap_triggers_exist(test_engine):
    with test_engine.connect() as connection:
        triggers = connection.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='trigger' ORDER BY name"
            )
        ).scalars().all()

    assert "prevent_overlapping_journey_seats_insert" in triggers
    assert "prevent_overlapping_journey_seats_update" in triggers
