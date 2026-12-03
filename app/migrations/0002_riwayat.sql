-- Qalun in the app (docs/specs/2026-12-03-qalun-in-the-app.md): the riwayat a person works on, comma-separated.
ALTER TABLE people ADD COLUMN riwayat TEXT NOT NULL DEFAULT 'warsh';
