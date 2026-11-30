create table public.exhibition_media (
    submission_id uuid primary key,
    banner_path varchar(512),
    object_prefix text unique not null,
    ready boolean not null default false,
    retry_at timestamptz not null default now()
);
alter table public.exhibition_media enable row level security;
revoke all on public.exhibition_media from anon, authenticated;
grant select, insert, update, delete on public.exhibition_media to service_role;
-- This table intentionally has no cascading foreign key. The worker needs the
-- object prefix after a submission or exhibition is deleted to remove its media.
