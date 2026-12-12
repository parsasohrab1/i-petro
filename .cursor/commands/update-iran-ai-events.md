---
description: Daily research and refresh of Iranian AI events through the end of Jalali 1405
---

# Update Iranian AI events

1. Read `events_seed.json`, `agent/events.py`, `agent/dashboard.py`, and `docs/CURSOR_DAILY_IRAN_AI_EVENTS.md`.
2. Research Iranian events only for the target calendar scope: 1405/01/01 through 1405/12/29. Include AI-native events and clearly relevant applied-AI events (AI/software, data science, machine learning, computer vision, AI in health, AI in industry/energy, AI in smart cities, AI competitions, public-sector AI calls, and AI workshops/webinars). Include events already held during 1405 as well as future events through year-end.
3. Prefer official organizer, university, government, conference, and venue pages. Secondary event calendars and professional association channels may be used for discovery, but mark single-source or conflicting dates as `to_verify`. Never invent dates, venues, organizers, fees, or registration deadlines. Use `tba` if no reliable date is available.
4. Normalize Iranian dates to Jalali Persian text with the year and venue in `date_fa`; also populate Gregorian `start` and `end` when the date can be converted reliably. Set `region=iran`; online events hosted by Iranian organizations should use `city=آنلاین` or the organizer's city plus آنلاین.
5. Deduplicate by event identity, preserve existing user participation `status`, IDs, and notes, and update source URLs/date status when new evidence is stronger. Do not delete historical 1405 events.
6. Keep global events already in the file; do not broaden this task into a world-events refresh.
7. Update `events_seed.json` only with evidence-backed changes. Ensure every Iranian entry has a meaningful `date_fa`, `url` where available, and `source`.
8. Run `python -m pytest tests/test_iran_ai_events_calendar.py -q` and `python -m agent dashboard`. Inspect the generated dashboard diff and ensure the Events page includes all Iranian events from Jalali 1405, including completed events.
9. Commit and push only the event calendar, event/dashboard code, tests, and generated dashboard if it is tracked. Use commit message `Daily Iran AI events update YYYY-MM-DD`. Do not modify unrelated projects, article files, tender records, or investor lists.

Report: count of total Iran events, confirmed / to-verify / TBA counts, new IDs, changed dates, and any source gaps.
