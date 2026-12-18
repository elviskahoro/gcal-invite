"""Render a :class:`GoogleInvite` as a short markdown comment."""

from datetime import datetime

from gcal_invite.parser import GoogleInvite, Person

_STATUS = {
    "ACCEPTED": "yes",
    "DECLINED": "no",
    "TENTATIVE": "maybe",
}
_FREQ = {"DAILY": "daily", "WEEKLY": "weekly", "MONTHLY": "monthly", "YEARLY": "yearly"}


def _clock(value: datetime) -> str:
    text = value.strftime("%I:%M %p").lstrip("0")
    return text.replace(":00 ", " ")


def _when(invite: GoogleInvite) -> str:
    start, end = invite.start, invite.end
    if start is None:
        return "unknown"
    if not isinstance(start, datetime):
        text = start.strftime("%a %b %d, %Y").replace(" 0", " ")
        return f"{text} (all day)"
    day = start.strftime("%a %b %d, %Y").replace(" 0", " ")
    zone = start.strftime("%Z")
    span = _clock(start)
    if isinstance(end, datetime):
        same_day = end.date() == start.date()
        span += f" – {_clock(end)}" if same_day else ""
        if not same_day:
            span += f" → {end.strftime('%a %b %d')} {_clock(end)}"
    return f"{day}, {span} {zone}".strip()


def _person(person: Person) -> str:
    name = person.name if person.name and person.name != person.email else ""
    label = f"{name} <{person.email}>" if name else person.email
    status = _STATUS.get(person.status)
    return f"{label} ({status})" if status else label


def _recurrence(rule: str) -> str:
    parts = dict(p.split("=", 1) for p in rule.split(";") if "=" in p)
    freq = _FREQ.get(parts.get("FREQ", ""))
    return f"Repeats {freq}" if freq else "Repeats"


def render_markdown(invite: GoogleInvite) -> str:
    """Title, time, place, join info, people and RSVP link; no Google boilerplate."""
    kind = {
        "CANCEL": "cancelled",
        "REPLY": "response",
    }.get(invite.method, "updated" if invite.updated else "invitation")
    lines = [f"**📅 {invite.title}** ({kind})", f"- When: {_when(invite)}"]
    if invite.recurrence:
        lines.append(f"- {_recurrence(invite.recurrence)}")
    if invite.meet_url:
        lines.append(f"- Join: {invite.meet_url}")
    if invite.dial_in:
        lines.append(f"- Phone: {invite.dial_in}")
    place = invite.location
    if invite.meet_url and invite.meet_url in place:
        place = place.replace(invite.meet_url, "").strip(" ;")
    if place and not place.lower().startswith("see attached google meet"):
        lines.append(f"- Where: {place}")
    if invite.organizer:
        lines.append(f"- Organizer: {_person(invite.organizer)}")
    if invite.guests:
        lines.append(f"- Guests: {', '.join(_person(g) for g in invite.guests)}")
    if invite.view_url:
        lines.append(f"- [View / RSVP in Google Calendar]({invite.view_url})")
    if invite.description:
        lines.extend(["", invite.description])
    return "\n".join(lines)


__all__ = ["render_markdown"]
