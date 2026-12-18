"""Parse a Google Calendar invitation from its iCalendar attachment."""

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from icalendar import Calendar

GOOGLE_PRODID = "Google Inc//Google Calendar"
# Google appends a machine section to DESCRIPTION, fenced by lines of "-::~:~".
_GOOGLE_BLOCK = re.compile(r"\s*-::~.*", re.DOTALL)
_DIAL = re.compile(r"Or dial:\s*(?P<phone>[^\n]+?)\s+PIN:\s*(?P<pin>[\d ]+)#?")
_VIEW_URL = re.compile(
    r"(?:View all guest info|view more details)\s+(https://calendar\.google\.com/\S+)",
)
_HTML_TAG = re.compile(r"<[^>]+>")


@dataclass
class Person:
    name: str
    email: str
    status: str = ""  # ACCEPTED, DECLINED, TENTATIVE, NEEDS-ACTION


@dataclass
class GoogleInvite:
    title: str
    method: str  # REQUEST, CANCEL, REPLY, ...
    start: date | datetime | None = None
    end: date | datetime | None = None
    location: str = ""
    meet_url: str = ""
    dial_in: str = ""
    description: str = ""
    organizer: Person | None = None
    guests: list[Person] = field(default_factory=list)
    recurrence: str = ""
    updated: bool = False
    view_url: str = ""


def _address(value: object) -> str:
    return str(value).removeprefix("mailto:").removeprefix("MAILTO:").strip()


def _person(value: Any) -> Person:  # noqa: ANN401
    email = _address(value)
    params = getattr(value, "params", {})
    return Person(
        name=str(params.get("CN") or ""),
        email=email,
        status=str(params.get("PARTSTAT") or ""),
    )


def _description(raw: str) -> str:
    text = _HTML_TAG.sub("", _GOOGLE_BLOCK.sub("", raw)).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


def parse(ics: str | bytes, text: str = "") -> GoogleInvite | None:
    """The invite in ``ics``, or ``None`` if it is not a Google Calendar one.

    ``text`` is the email's plain-text part; it only supplies the "view in
    Google Calendar" link, which the iCalendar data lacks.
    """
    try:
        calendar = Calendar.from_ical(ics)
    except ValueError:
        return None
    if GOOGLE_PRODID not in str(calendar.get("PRODID", "")):
        return None
    event = next(iter(calendar.walk("VEVENT")), None)
    if event is None:
        return None
    attendees = event.get("ATTENDEE") or []
    if not isinstance(attendees, list):
        attendees = [attendees]
    start, end = event.get("DTSTART"), event.get("DTEND")
    raw = str(event.get("DESCRIPTION") or "")
    dial = _DIAL.search(raw)
    rrule = event.get("RRULE")
    organizer = event.get("ORGANIZER")
    view = _VIEW_URL.search(text)
    return GoogleInvite(
        title=str(event.get("SUMMARY") or "Untitled event").strip(),
        method=str(calendar.get("METHOD") or "REQUEST").upper(),
        start=start.dt if start else None,
        end=end.dt if end else None,
        location=str(event.get("LOCATION") or "").strip(),
        meet_url=str(event.get("X-GOOGLE-CONFERENCE") or "").strip(),
        dial_in=f"{dial['phone']} PIN {dial['pin'].strip()}" if dial else "",
        description=_description(raw),
        organizer=_person(organizer) if organizer else None,
        guests=[_person(a) for a in attendees],
        recurrence=rrule.to_ical().decode() if rrule else "",
        updated=int(event.get("SEQUENCE") or 0) > 0,
        view_url=view[1] if view else "",
    )
