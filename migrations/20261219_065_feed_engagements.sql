-- Private per-viewer summaries only. No event stream or client-supplied scores.
create table inkfig_internal.work_engagements (
    user_id uuid not null references public.user_accounts(user_id) on delete cascade,
    work_id uuid not null references public.works(work_id) on delete cascade,
    last_seen_at timestamptz,
    best_ms integer not null default 0 check (best_ms >= 0),
    score real not null default 0 check (score between 0 and 0.75),
    scored_at timestamptz,
    hidden_at timestamptz,
    primary key (user_id, work_id)
);
alter table inkfig_internal.work_engagements enable row level security;
revoke all on inkfig_internal.work_engagements from public, anon, authenticated;
grant select,insert,update,delete on inkfig_internal.work_engagements to service_role;
create index engagement_work_idx on inkfig_internal.work_engagements(work_id);
create index engagement_recent_idx on inkfig_internal.work_engagements(user_id,last_seen_at desc);
create index engagement_signal_idx on inkfig_internal.work_engagements(user_id,scored_at desc) where score > 0;
create index engagement_retention_idx on inkfig_internal.work_engagements(last_seen_at)
    where hidden_at is null;
create index engagement_expired_score_idx on inkfig_internal.work_engagements(scored_at)
    where scored_at is not null;
