-- Keep the decision and work metadata even when their private media is erased.
-- A storage retry must survive a subsequent deletion of the work or participant.
create table inkfig_internal.exhibition_media_deletions (
    work_id uuid primary key,
    owner_user_id uuid not null,
    storage_path text not null,
    storage_bucket text not null check (storage_bucket in ('works-review','inkfig-video-staging')),
    requested_at timestamptz not null default clock_timestamp(),
    attempted_at timestamptz,
    media_deleted_at timestamptz
);
revoke all on inkfig_internal.exhibition_media_deletions from public, anon, authenticated;
create index exhibition_media_deletions_pending
    on inkfig_internal.exhibition_media_deletions (attempted_at nulls first, requested_at)
    where media_deleted_at is null;
