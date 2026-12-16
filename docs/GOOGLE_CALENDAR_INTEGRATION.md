# Google Calendar integration for i-Petro

## Status

This change records the implementation contract and rollout plan. It does **not** claim that OAuth, Calendar API calls, UI controls, or live reminders are deployed. Those require Google Cloud OAuth credentials and a deployed HTTPS callback URL.

## Product scope

Calendar integration is a shared capability of the BPMS task engine, not a Training-only feature.

Entry points:
- Events → Training: an **Add to Google Calendar** action for each training item.
- Every task with an assigned owner: the same action, available from task details and task creation/assignment flows.
- Member profile/settings: connect, reconnect, and disconnect Google Calendar; show connection status and last sync.
- BPMS task engine: create, update, reassign, and complete calendar entries.

## Identity and authorization

1. i-Petro authenticates the member using its existing session.
2. The member explicitly connects their own Google account through OAuth 2.0 Authorization Code flow.
3. Request the narrow `https://www.googleapis.com/auth/calendar.events` scope only. Do not request full calendar access.
4. Use a cryptographically random, single-use OAuth state bound to the i-Petro member/session, validate it on callback, and use PKCE where supported.
5. Match the Google account email to the member email for display/verification, but never treat an email address as authorization.
6. Encrypt refresh tokens at rest using a server-side key held in deployment secrets. Never store credentials or tokens in Git, browser local storage, task descriptions, or logs.
7. Provide disconnect/revocation and token deletion. Do not connect a shared service account to employees' personal calendars.

## Event lifecycle

Use a stable private extended property containing the i-Petro task/event ID to make synchronization idempotent.

- Assignment to a member with a connected calendar: offer or perform the configured sync and persist the returned Google event ID.
- Reassignment: remove/update the old owner's event and create/update the new owner's event only after authorization is available.
- Due-date/title changes: patch the existing Google event instead of creating duplicates.
- Completion/cancellation: mark the event cancelled or remove the managed event according to the member's preference; stop reminders.
- Missing/invalid token: mark sync as needing attention and ask the member to reconnect. Do not silently fall back to another person's calendar.
- Store sync status, Google event ID, calendar ID, last sync time, and last error without storing access tokens in task documents.

## Reminders and daily notifications

Calendar event reminders are event-specific; they are not a substitute for the existing daily task monitor. Keep the current daily workflow as the source for daily digest notifications. It should:
- resolve the current assignee from BPMS data at run time;
- send each member only their own open/overdue task reminders;
- include a deep link to the i-Petro task and the Google Calendar event when available;
- stop reminders when a task is completed, cancelled, or reassigned;
- deduplicate by task, recipient, reminder date, and reminder type;
- never publish private task titles, member email addresses, or OAuth data in public GitHub Issues.

A daily digest can be sent by the existing authenticated notification channels. Google Calendar sync should create/update events; it should not be misrepresented as a guaranteed push-notification delivery mechanism.

## Proposed API contract

All routes require an authenticated i-Petro session. Mutating routes also require the existing CSRF header.

- `GET /api/integrations/google-calendar/status`: connection status for current member.
- `GET /api/integrations/google-calendar/connect`: start OAuth and redirect to Google.
- `GET /api/integrations/google-calendar/callback`: validate state, exchange code, verify account, encrypt and persist tokens.
- `POST /api/integrations/google-calendar/disconnect`: revoke where possible and delete stored credentials.
- `POST /api/integrations/google-calendar/sync-task/{task_id}`
- `POST /api/integrations/google-calendar/sync-my-tasks`: upsert the current task's calendar event for its assigned member.
- `DELETE /api/integrations/google-calendar/task-event/{task_id}`: remove the managed event and clear its mapping.

The server must authorize task visibility and assignment changes using existing BPMS permissions. A caller must not be able to write to another member's calendar by supplying their email or member ID.

## Configuration (deployment secrets only)

- `GOOGLE_CALENDAR_CLIENT_ID`
- `GOOGLE_CALENDAR_CLIENT_SECRET`
- `GOOGLE_CALENDAR_REDIRECT_URI` (HTTPS production callback)
- `GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY` (dedicated key; never reuse session/password keys)

Do not add real values to `.env.example`, workflow YAML, or repository secrets documentation.

## Training records

Training items should be stored as structured events with at least:
`id`, `title`, `start_at`, `end_at` (or an explicit all-day/date-only value), `timezone`, `url`, `category`, `owner_id`, and `calendar_sync_status`.

For on-demand training without a fixed start time, create an all-day task/deadline only if a due date is explicitly set. Do not invent a meeting time. The six SPE training entries supplied for the Training subtab should retain their source URLs and be represented as on-demand items unless a verified schedule exists.

## Acceptance tests

- An unconnected member sees a connect action and a clear explanation.
- OAuth state mismatch, expired state, missing code, and token-exchange errors fail safely.
- A member can connect only their own Google account.
- Two members connecting separate Google accounts receive events only in their respective calendars.
- Repeated sync produces one event, not duplicates.
- Updating a task updates its event.
- Reassignment removes the prior mapping and syncs to the new owner's calendar only after authorization.
- Completion stops subsequent reminders.
- Revoked credentials are detected and surfaced as reconnect-required.
- Existing daily task monitoring continues to work if Google Calendar is disconnected or unavailable.
- Automated tests use mocked Google responses; no real user token is required in CI.

## Rollout sequence

1. Confirm production HTTPS origin and configure Google Cloud OAuth consent/client.
2. Implement encrypted token persistence and OAuth routes.
3. Implement Calendar API adapter with mocked unit tests.
4. Add member settings UI and Training/task action controls.
5. Wire task lifecycle events and the daily digest.
6. Run two-member end-to-end testing, then enable behind a feature flag.


## Local development implementation

The backend router is implemented in `server/google_calendar.py` and mounted by `server/app.py`.
The database schema stores one encrypted OAuth credential per i-Petro member, short-lived
session-bound OAuth states, and idempotent task-to-event mappings.

For local development, set `COOKIE_SECURE=0` for the HTTP-only local instance, then open i-Petro at **http://localhost:8088/** (not the
`ipetro.local` alias) and configure the exact Google OAuth redirect URI:

`http://localhost:8088/api/integrations/google-calendar/callback`

Environment variables:

- `GOOGLE_CALENDAR_CLIENT_ID`
- `GOOGLE_CALENDAR_CLIENT_SECRET`
- `GOOGLE_CALENDAR_REDIRECT_URI=http://localhost:8088/api/integrations/google-calendar/callback`
- `GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY` — generate with
  `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`

The Google OAuth consent screen must include the Calendar Events scope and the
test accounts must be added as test users while the app remains in Testing mode.
Never commit these values. The redirect URI must match exactly in Google Cloud.

Implemented authenticated endpoints:

- `GET /api/integrations/google-calendar/status`
- `GET /api/integrations/google-calendar/connect`
- `GET /api/integrations/google-calendar/callback`
- `POST /api/integrations/google-calendar/disconnect`
- `POST /api/integrations/google-calendar/sync-task/{task_id}`

Task synchronization is member-scoped: only the current assignee may create/update
the event. A task with a due date becomes an all-day event; a task without a valid
due date is not assigned an invented time. Completed/cancelled tasks remove the
mapped event when synchronized. OAuth credentials are encrypted at rest; OAuth
state is single-use, short-lived, and bound to the current i-Petro session.

This phase provides the backend OAuth and task-event API plus global dashboard controls for per-member connect/disconnect and syncing that member's assigned tasks. The Training-specific date/time controls,
automatic lifecycle hooks for every task mutation, daily background synchronization,
and production HTTPS rollout remain follow-up work. Users can explicitly sync all of their assigned tasks from the dashboard. Automatic event updates on every task edit/reassignment and Training-specific calendar entries remain follow-up work; this is not yet a fully automatic integration.
