CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE datasets (
 dataset_id text PRIMARY KEY, kind text NOT NULL CHECK(kind IN ('live','demo')),
 title text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), snapshot_at timestamptz,
 manifest_sha256 text, source_description text NOT NULL, manifest jsonb
);
CREATE TABLE ingest_runs (
 run_id uuid PRIMARY KEY, dataset_id text NOT NULL REFERENCES datasets,
 job_kind text NOT NULL, started_at timestamptz NOT NULL, ended_at timestamptz,
 status text NOT NULL CHECK(status IN ('running','success','partial','failed','skipped')),
 url text, http_status integer, source_generated_at timestamptz, fetched_at timestamptz,
 counts jsonb NOT NULL DEFAULT '{}', error_code text, body_sha256 text, raw_reference text,
 raw_expired_at timestamptz, elapsed_ms double precision,
 UNIQUE(dataset_id,run_id)
);
CREATE TABLE events (
 dataset_id text NOT NULL REFERENCES datasets, event_id varchar(128) NOT NULL,
 origin_at timestamptz NOT NULL, source_updated_at timestamptz NOT NULL,
 location geometry(Point,4326) NOT NULL, magnitude double precision, depth_km double precision,
 payload jsonb NOT NULL, current_version_id bigint, current_payload_hash text NOT NULL,
 first_observed_at timestamptz NOT NULL, last_observed_at timestamptz NOT NULL,
 is_deleted boolean NOT NULL DEFAULT false, deleted_observed_at timestamptz,
 unresolved_conflict boolean NOT NULL DEFAULT false,
 PRIMARY KEY(dataset_id,event_id), CHECK(depth_km IS NULL OR depth_km BETWEEN -100 AND 1000)
);
CREATE TABLE event_versions (
 version_id bigserial PRIMARY KEY, dataset_id text NOT NULL, event_id varchar(128) NOT NULL,
 source_updated_at timestamptz NOT NULL, observed_at timestamptz NOT NULL,
 ingest_run_id uuid NOT NULL, canonical_hash text NOT NULL, raw_feature_hash text NOT NULL,
 normalized_payload jsonb NOT NULL, raw_feature jsonb NOT NULL,
 change_kind text NOT NULL CHECK(change_kind IN ('initial','parameters','review_status','metadata_only','out_of_order','conflict','deletion')),
 changed_fields jsonb NOT NULL, became_current boolean NOT NULL,
 FOREIGN KEY(dataset_id,event_id) REFERENCES events DEFERRABLE INITIALLY DEFERRED,
 FOREIGN KEY(dataset_id,ingest_run_id) REFERENCES ingest_runs(dataset_id,run_id),
 UNIQUE(dataset_id,event_id,source_updated_at,canonical_hash),
 UNIQUE(dataset_id,event_id,version_id)
);
ALTER TABLE events ADD CONSTRAINT current_version_event_fk FOREIGN KEY(dataset_id,event_id,current_version_id)
 REFERENCES event_versions(dataset_id,event_id,version_id) DEFERRABLE INITIALLY DEFERRED;
CREATE INDEX events_location_gist ON events USING gist(location);
CREATE INDEX events_origin ON events(dataset_id,origin_at,event_id);
CREATE INDEX events_updated ON events(dataset_id,source_updated_at);
CREATE INDEX versions_lookup ON event_versions(dataset_id,event_id,version_id DESC);
CREATE TABLE quarantined_features (
 quarantine_id bigserial PRIMARY KEY, dataset_id text NOT NULL, run_id uuid NOT NULL,
 feature_index integer NOT NULL, reason_code text NOT NULL, raw_feature jsonb NOT NULL,
 observed_at timestamptz NOT NULL,
 FOREIGN KEY(dataset_id,run_id) REFERENCES ingest_runs(dataset_id,run_id)
);
CREATE TABLE coverage_intervals (
 coverage_id bigserial PRIMARY KEY, dataset_id text NOT NULL, job_id uuid NOT NULL,
 start_at timestamptz NOT NULL, end_at timestamptz NOT NULL,
 bbox jsonb NOT NULL DEFAULT '[94,-12,142,7]', acquisition_min_magnitude double precision NOT NULL DEFAULT 3.5,
 completed_at timestamptz NOT NULL, quality text NOT NULL CHECK(quality IN ('complete','partial')),
 FOREIGN KEY(dataset_id,job_id) REFERENCES ingest_runs(dataset_id,run_id), CHECK(start_at<end_at)
);
CREATE TABLE worker_state (
 dataset_id text PRIMARY KEY REFERENCES datasets, heartbeat_at timestamptz, started_at timestamptz,
 last_checked_at timestamptz, last_fetch_success_at timestamptz, last_validated_at timestamptz,
 last_complete_ingest_at timestamptz, source_generated_at timestamptz,
 last_failure_at timestamptz, error_code text, next_allowed_at timestamptz,
 watermark timestamptz, full_reconciled_at timestamptz, bootstrap_end timestamptz,
 bootstrap_cursor timestamptz, quality text NOT NULL DEFAULT 'unknown'
);
