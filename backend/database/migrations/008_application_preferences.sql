CREATE TABLE application_preferences (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    preferences_json TEXT NOT NULL CHECK (json_valid(preferences_json))
);
