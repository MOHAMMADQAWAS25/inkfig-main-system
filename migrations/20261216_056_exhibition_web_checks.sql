-- New submissions only. No existing media is read or queued by this migration.
create table inkfig_internal.exhibition_web_checks (
    work_id uuid primary key references public.works(work_id) on delete cascade,
    status text not null default 'pending'
        check (status in ('pending','retrying','matched','clear','unavailable')),
    sources jsonb not null default '[]'::jsonb check (jsonb_typeof(sources) = 'array'),
    attempts integer not null default 0 check (attempts between 0 and 3),
    due_at timestamptz not null default now(),
    check ((status = 'matched') = (jsonb_array_length(sources) > 0))
);
revoke all on inkfig_internal.exhibition_web_checks from public, anon, authenticated;
create index exhibition_web_checks_due on inkfig_internal.exhibition_web_checks(due_at)
    where status in ('pending','retrying');
