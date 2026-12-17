CREATE TABLE executive_reports (
    id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    version_sha256 TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    snapshot_json TEXT NOT NULL CHECK (json_valid(snapshot_json)),
    FOREIGN KEY (project_id, dataset_id) REFERENCES datasets(project_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (dataset_id, version_id, version_sha256)
        REFERENCES dataset_versions(dataset_id, id, sha256) ON DELETE RESTRICT
);

CREATE INDEX executive_reports_by_version
    ON executive_reports(project_id, dataset_id, version_id, created_at DESC, id);
