-- The correction app's tables (spec §7). Nothing is stored for a person before they accept the consent screen.
CREATE TABLE people (
  id INTEGER PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE consents (
  id INTEGER PRIMARY KEY,
  person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  version TEXT NOT NULL,
  training INTEGER NOT NULL,   -- recordings may be used to train and test the model
  publish INTEGER NOT NULL,    -- may be included if a model or dataset is published
  credit INTEGER NOT NULL,     -- may be credited by name
  created_at TEXT NOT NULL
);
CREATE TABLE answers (
  id INTEGER PRIMARY KEY,
  person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  job TEXT NOT NULL,           -- check | riwayat | record | question
  item TEXT NOT NULL,          -- word id, difference id, script id, question id
  value TEXT NOT NULL,         -- JSON
  note TEXT NOT NULL DEFAULT '',
  voice_id INTEGER,            -- a voice note (recordings.id)
  content_version TEXT NOT NULL,
  client_id TEXT NOT NULL,     -- set by the phone, so a resent answer is stored once
  created_at TEXT NOT NULL,
  UNIQUE (person_id, client_id)
);
CREATE INDEX answers_item ON answers (person_id, job, item, id);
CREATE TABLE recordings (
  id INTEGER PRIMARY KEY,
  person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  kind TEXT NOT NULL,          -- test | voice
  item TEXT NOT NULL,          -- script id or word id
  r2_key TEXT NOT NULL,
  mime TEXT NOT NULL,
  size INTEGER NOT NULL,
  duration REAL NOT NULL DEFAULT 0,
  content_version TEXT NOT NULL,
  client_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (person_id, client_id)
);
