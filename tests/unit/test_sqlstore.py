"""SQLite housekeeping constants (app.sqlstore)."""

from app import sqlstore


def test_retention_periods_are_declared():
    assert sqlstore.OUTBOX_DONE_DAYS == 7 and sqlstore.SESSION_ENDED_DAYS == 7
    assert sqlstore.NOTIFICATION_READ_DAYS == 90
