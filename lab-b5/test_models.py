"""Tester för datamodeller."""

from datetime import datetime

import pytest

from models import Event, TimeSlot


def test_event_creation() -> None:
    """Test: Skapa en giltig händelse."""
    event = Event(
        event_id="evt1",
        title="Möte",
        slot=TimeSlot(datetime(2024, 3, 15, 10, 0), datetime(2024, 3, 15, 11, 0)),
        participants=["sara"],
    )
    assert event.event_id == "evt1"
    assert event.title == "Möte"
    assert len(event.participants) == 1
    assert not event.cancelled


def test_timeslot_invalid_times() -> None:
    """Test: Sluttid före starttid ska ge fel."""
    with pytest.raises(ValueError):
        TimeSlot(datetime(2024, 3, 15, 11, 0), datetime(2024, 3, 15, 10, 0))


def test_timeslot_overlaps_yes() -> None:
    """Test: Två tidsfönster som överlappar."""
    a = TimeSlot(datetime(2024, 3, 15, 10, 0), datetime(2024, 3, 15, 11, 0))
    b = TimeSlot(datetime(2024, 3, 15, 10, 30), datetime(2024, 3, 15, 11, 30))
    assert a.overlaps(b)
    assert b.overlaps(a)  # Symmetrisk


def test_event_duration() -> None:
    """Event.duration_minutes() ger rätt antal minuter,
    alltså längden på händelsens tidsfönster."""
    event = Event(
        event_id="evt22",
        title="Möte",
        slot=TimeSlot(datetime(2026, 3, 15, 10, 0), datetime(2026, 3, 15, 11, 0)),
        participants=["karl"],
    )
    assert event.duration_minutes() == 60


def test_timeslot_duration_and_str() -> None:
    """En TimeSlot räknar ut sin längd i minuter och skrivs ut som "HH:MM-HH:MM"."""
    a = TimeSlot(datetime(1974, 3, 15, 13, 45), datetime(1974, 3, 15, 15, 45))
    assert a.duration_minutes() == 120
    assert str(a) == "13:45-15:45"


def test_timeslot_overlaps_start_where_first_ends() -> None:
    """Testar overlaps på två timeslotts där den andra börjar exakt när den första slutar, ska bli False"""
    a = TimeSlot(datetime(1974, 3, 15, 13, 45), datetime(1974, 3, 15, 15, 45))
    b = TimeSlot(datetime(1974, 3, 15, 15, 45), datetime(1974, 3, 15, 17, 45))
    assert a.overlaps(b) == False


def test_timeslot_overlaps_exact_same() -> None:
    """Testar overlaps på två timeslotts där båda är exakt samma, blir True."""
    a = TimeSlot(datetime(1974, 3, 15, 13, 45), datetime(1974, 3, 15, 15, 45))
    b = TimeSlot(datetime(1974, 3, 15, 13, 45), datetime(1974, 3, 15, 15, 45))
    assert a.overlaps(b) == True
