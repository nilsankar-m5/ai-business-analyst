ALTER TABLE dataset_columns ADD COLUMN semantic_role TEXT;
ALTER TABLE dataset_versions ADD COLUMN transformation_json TEXT;
ALTER TABLE dataset_versions ADD COLUMN confirmation_id TEXT;

CREATE UNIQUE INDEX dataset_versions_by_confirmation
ON dataset_versions(confirmation_id) WHERE confirmation_id IS NOT NULL;
