CREATE TABLE projects (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE datasets (
    id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(id),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    original_filename TEXT NOT NULL,
    source_format TEXT NOT NULL CHECK (source_format IN ('csv', 'xlsx')),
    source_key TEXT NOT NULL UNIQUE,
    source_sha256 TEXT NOT NULL CHECK (length(source_sha256) = 64),
    source_size INTEGER NOT NULL CHECK (source_size > 0),
    worksheet TEXT,
    parsing_options TEXT NOT NULL,
    active_version_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id, active_version_id) REFERENCES dataset_versions(dataset_id, id)
        DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE dataset_versions (
    id TEXT PRIMARY KEY NOT NULL,
    dataset_id TEXT NOT NULL REFERENCES datasets(id),
    version_number INTEGER NOT NULL CHECK (version_number > 0),
    parent_version_id TEXT,
    storage_format TEXT NOT NULL CHECK (storage_format IN ('csv', 'xlsx', 'parquet')),
    storage_key TEXT NOT NULL UNIQUE,
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    size_bytes INTEGER NOT NULL CHECK (size_bytes > 0),
    row_count INTEGER NOT NULL CHECK (row_count > 0),
    column_count INTEGER NOT NULL CHECK (column_count > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (dataset_id, id),
    UNIQUE (dataset_id, version_number),
    CHECK ((version_number = 1 AND parent_version_id IS NULL AND storage_format IN ('csv', 'xlsx'))
        OR (version_number > 1 AND parent_version_id IS NOT NULL AND storage_format = 'parquet')),
    CHECK (id <> parent_version_id),
    FOREIGN KEY (dataset_id, parent_version_id) REFERENCES dataset_versions(dataset_id, id)
);

CREATE TABLE dataset_columns (
    version_id TEXT NOT NULL REFERENCES dataset_versions(id),
    position INTEGER NOT NULL CHECK (position >= 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    inferred_type TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (version_id, position),
    UNIQUE (version_id, name)
);

CREATE INDEX datasets_by_project ON datasets(project_id, created_at, id);
CREATE INDEX datasets_by_source ON datasets(project_id, source_sha256);
CREATE INDEX versions_by_parent ON dataset_versions(dataset_id, parent_version_id);
