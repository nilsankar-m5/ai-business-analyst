CREATE TABLE pending_application_reset (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    operation TEXT NOT NULL CHECK (operation IN ('workspace', 'factory')),
    manifest TEXT NOT NULL
);

CREATE TABLE application_reset_revision (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    revision INTEGER NOT NULL DEFAULT 0 CHECK (revision >= 0)
);
INSERT INTO application_reset_revision (id) VALUES (1);
