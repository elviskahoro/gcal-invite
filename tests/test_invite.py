from pathlib import Path

from gcal_invite import parse, render_markdown

HERE = Path(__file__).parent
ICS = (HERE / "google_request.ics").read_text()
TEXT = (HERE / "google_request.txt").read_text()


def test_renders_the_e2b_invite() -> None:
    invite = parse(ICS, TEXT)
    assert invite is not None
    out = render_markdown(invite)
    assert out.startswith("**📅 Interview with E2B** (invitation)")
    assert "- When: Mon Dec 21, 2026, 6 AM – 6:30 AM PST" in out
    assert "- Join: https://meet.google.com/irg-piaq-ejv" in out
    assert "- Phone: (US) +1 252-776-9028 PIN 357823303" in out
    assert "- Organizer: James Fitzpatrick <jfitzpatrick@e2b.dev>" in out
    assert "- Guests: elvis@elvis.ai" in out
    assert "[View / RSVP in Google Calendar](https://calendar.google.com/" in out
    assert "To cancel or reschedule, use this link: https://you.ashbyhq.com/" in out
    assert "Forwarding this invitation" not in out
    assert "Where:" not in out


def test_cancel_and_update() -> None:
    cancel = parse(ICS.replace("METHOD:REQUEST", "METHOD:CANCEL"))
    assert cancel and "(cancelled)" in render_markdown(cancel)
    update = parse(ICS.replace("SEQUENCE:0", "SEQUENCE:2"))
    assert update and "(updated)" in render_markdown(update)


def test_all_day_and_recurring() -> None:
    ics = (
        ICS.replace(
            "DTSTART;TZID=America/Los_Angeles:20261221T060000",
            "DTSTART;VALUE=DATE:20261221\nRRULE:FREQ=WEEKLY",
        )
        .replace("DTEND;TZID=America/Los_Angeles:20261221T063000", "DTEND;VALUE=DATE:20261222")
    )
    invite = parse(ics)
    assert invite
    out = render_markdown(invite)
    assert "Mon Dec 21, 2026 (all day)" in out
    assert "- Repeats weekly" in out


def test_non_google_or_garbage_is_none() -> None:
    assert parse(ICS.replace("Google Inc//Google Calendar", "Acme//Cal")) is None
    assert parse("not a calendar") is None
