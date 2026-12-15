-- Only the backend may read job state. No payloads, credentials or URLs.
create table inkfig_internal.media_jobs (
    work_id uuid primary key references public.works(work_id) on delete cascade,
    job_id uuid unique not null,
    kind text not null check (kind in ('image', 'video')),
    state text not null check (state in ('queued', 'processing', 'published', 'pending_review', 'failed')),
    attempts integer not null default 0,
    error_status integer,
    error_detail text,
    changed_at timestamptz not null default clock_timestamp()
);
revoke all on inkfig_internal.media_jobs from public, anon, authenticated;
create index media_jobs_outbox on inkfig_internal.media_jobs(changed_at)
    where state in ('queued','processing');
