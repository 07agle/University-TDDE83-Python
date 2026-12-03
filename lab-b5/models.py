"""Datamodeller för kalendersystemet.

Den här modulen definierar dataklasser för tidsfönster och händelser.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

type EventId = str
type Participant = str


@dataclass(frozen=True)
class TimeSlot:
    """Ett tidsfönster med start- och sluttid.

    Ett tidsfönster är ett värde och går inte att ändra efter att det
    har skapats.

    Attribut:
        start: Starttidpunkt
        end: Sluttidpunkt
    """
    start : datetime
    end : datetime

    def __post_init__(self) -> None:
        """Validerar att tidsfönstret är giltigt efter skapande."""
        if self.end <= self.start:
            raise ValueError("Sluttid måste vara efter starttid")

    def duration_minutes(self) -> int:
        """Beräknar tidsfönstrets längd i minuter.

        Returns:
            Antalet hela minuter från start till slut.
        """
        delta_days = self.end.day - self.start.day
        delta_hours = self.end.hour - self.start.hour
        delta_minutes = self.end.minute - self.start.minute

        minutes_in_days = delta_days * 24 * 60
        minutes_in_hours = delta_hours * 60

        total_minutes = minutes_in_days + minutes_in_hours + delta_minutes
        return total_minutes

    def overlaps(self, other: TimeSlot) -> bool:
        """Kontrollerar om detta tidsfönster överlappar ett annat.

        Två tidsfönster överlappar om de har någon tid gemensamt.
        Tidsfönster som bara möts vid en exakt tidpunkt, där det ena
        slutar när det andra börjar, räknas inte som överlapp.

        Args:
            other: Det andra tidsfönstret att jämföra med

        Returns:
            True om tidsfönstren överlappar, annars False
        """

        if (other.start > self.start and other.start < self.end) or (other.end > self.start and other.end < self.end) or \
            (other.start <= self.start and other.end >= self.end):
            return True
        
        """if other.start > self.start and other.start < self.end :
            return True
        if other.start < self.start and self.start < other.end:
           return True
        if other.start <= self.start and other.end >= self.end and self.start < other.end:#
            return True
        if self.start < other.start and other.start > self.end and self.start < other.end and other.end > self.end:#
            return True
        """
        return False

    def __str__(self) -> str:
        """Formaterar tidsfönstret som sträng.

        Returns:
            Tidsfönstret i formatet HH:MM-HH:MM, till exempel "10:00-11:30".
        """
        return f"{self.start.strftime("%H:%M")}-{self.end.strftime("%H:%M")}"


@dataclass
class Event:
    """En kalenderhändelse.

    En händelse går att ändra: den kan till exempel avbokas.

    Attribut:
        event_id: Unik identifierare för händelsen
        title: Titel/beskrivning av händelsen
        slot: Händelsens tidsfönster
        participants: Lista med deltagare (användarnamn/ID)
        cancelled: Om händelsen är avbokad
    """
    event_id: str
    title: str
    slot: TimeSlot
    participants : list[Participant] = field(default_factory=list)
    cancelled: bool = False


    def duration_minutes(self) -> int:
        """Beräknar händelsens längd i minuter.

        Returns:
            Antal minuter i händelsens tidsfönster
        """
        return self.slot.duration_minutes()

    def has_participant(self, participant: Participant) -> bool:
        """Kontrollerar om en viss person deltar.

        Args:
            participant: Deltagarens namn/ID

        Returns:
            True om personen deltar
        """
        if participant in self.participants:
            return True
        return False
