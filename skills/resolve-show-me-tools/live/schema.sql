CREATE TABLE IF NOT EXISTS rooms (
 id TEXT PRIMARY KEY, secret TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
 state TEXT NOT NULL DEFAULT '{"slides":{}}'
);
CREATE TABLE IF NOT EXISTS votes (
 room TEXT, round TEXT, person TEXT, target TEXT, value TEXT,
 PRIMARY KEY(room,round,person,target)
);
