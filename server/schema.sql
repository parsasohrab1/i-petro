CREATE TABLE IF NOT EXISTS users (
  id         text PRIMARY KEY,
  email      text UNIQUE NOT NULL,
  name       text NOT NULL DEFAULT '',
  pw_hash    text NOT NULL,
  role       text NOT NULL CHECK (role IN ('owner', 'admin', 'member')),
  active     boolean NOT NULL DEFAULT true,
  created    timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash text PRIMARY KEY,
  user_id    text NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created    timestamptz NOT NULL DEFAULT now(),
  expires    timestamptz NOT NULL
);
-- Firestore-style tree: a document path has an even number of segments, its collection (parent) the leading odd ones.
CREATE TABLE IF NOT EXISTS docs (
  path       text PRIMARY KEY,
  parent     text NOT NULL,
  id         text NOT NULL,
  data       jsonb NOT NULL,
  updated    timestamptz NOT NULL DEFAULT now(),
  updated_by text
);
CREATE INDEX IF NOT EXISTS docs_parent ON docs (parent);
CREATE TABLE IF NOT EXISTS assets (
  id      text PRIMARY KEY,
  name    text,
  mime    text,
  size    integer NOT NULL,
  data    bytea NOT NULL,
  owner   text,
  created timestamptz NOT NULL DEFAULT now()
);
-- who did what: logins and every change (kept 180 days)
CREATE TABLE IF NOT EXISTS audit (
  id      bigserial PRIMARY KEY,
  at      timestamptz NOT NULL DEFAULT now(),
  actor   text,
  action  text NOT NULL,
  path    text,
  ip      text
);
CREATE INDEX IF NOT EXISTS audit_at ON audit (at);
-- scoped tokens for external agents; only the hash is stored
CREATE TABLE IF NOT EXISTS agent_tokens (
  token_hash  text PRIMARY KEY,
  name        text UNIQUE NOT NULL,
  read_paths  text[] NOT NULL,
  write_paths text[] NOT NULL,
  created     timestamptz NOT NULL DEFAULT now(),
  expires     timestamptz NOT NULL,
  revoked     boolean NOT NULL DEFAULT false
);

-- Per-member Google Calendar OAuth credentials and idempotent iPetro event mapping.
CREATE TABLE IF NOT EXISTS google_calendar_tokens (
  user_id text PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  google_email text NOT NULL,
  credentials_enc bytea NOT NULL,
  connected_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS google_calendar_oauth_states (
  state text PRIMARY KEY,
  user_id text NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  session_hash text NOT NULL,
  expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS google_calendar_oauth_states_expiry ON google_calendar_oauth_states(expires_at);
CREATE TABLE IF NOT EXISTS google_calendar_events (
  task_id text PRIMARY KEY,
  owner_id text NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_id text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
