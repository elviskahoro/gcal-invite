# gcal-invite

Turns a Google Calendar invitation email (its `.ics` attachment plus the
plain-text part) into a short markdown summary. Google's template is fixed, so
the result is deterministic: no LLM, no HTML scraping.

```python
from gcal_invite import parse, render_markdown

invite = parse(ics_text, text=email_text)  # None unless it is a Google invite
if invite:
    print(render_markdown(invite))
```
