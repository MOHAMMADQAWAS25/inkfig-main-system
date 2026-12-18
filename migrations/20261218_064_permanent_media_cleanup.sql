-- A tombstone hides private previews immediately and survives the work row.
alter table inkfig_internal.exhibition_media_deletions
  drop constraint exhibition_media_deletions_storage_bucket_check,
  add constraint valid_media_bucket check(storage_bucket in
    ('works-review','inkfig-video-staging','works','inkfig-video-published')),
  add column cause text not null default 'sensitive' check(cause in
    ('sensitive','regular','ended','exhibition','orphan')),
  add column dispatched_at timestamptz,
  add column public_keys text[];

-- Only the service role can access these audit records, which contain no media.
create table inkfig_internal.deleted_exhibitions (
  exhibition_id uuid primary key, name text not null, actor uuid,
  deleted_at timestamptz not null default clock_timestamp(),
  history jsonb not null, submissions jsonb not null,
  banner_path text, logo_path text, asset_keys text[], assets_deleted_at timestamptz
);
alter table inkfig_internal.deleted_exhibitions enable row level security;
revoke all on inkfig_internal.deleted_exhibitions from public,anon,authenticated;
grant select,insert,update on inkfig_internal.deleted_exhibitions to service_role;
create index if not exists submission_work_lifecycle on public.exhibition_submissions(work_id,exhibition_id,status);
create index if not exists works_cleanup_path on public.works(storage_path);
create index if not exists works_cleanup_event on public.works(upload_exhibition_id)
 where upload_exhibition_id is not null;

-- Consider all links, including assignments created before direct uploads.
-- No visibility or block predicates: a hidden approved work is still approved.
create view inkfig_internal.ended_media with (security_invoker=true) as
select w.work_id,w.owner_user_id,w.storage_path,w.storage_bucket
from public.works w
where w.storage_bucket in ('works-review','inkfig-video-staging')
 and w.status='published'
 and not exists(select from inkfig_internal.exhibition_media_deletions d where d.work_id=w.work_id)
 and not exists(select from public.works other where other.storage_path=w.storage_path and other.work_id<>w.work_id)
 and (exists(select from public.exhibition_submissions s where s.work_id=w.work_id)
      or exists(select from public.exhibitions e where e.exhibition_id=w.upload_exhibition_id))
 and not exists(
   select from public.exhibition_submissions s join public.exhibitions e using(exhibition_id)
   where s.work_id=w.work_id and (s.status not in ('removed','withdrawn','rejected','expired')
     or coalesce(e.event_ends_at,e.event_at+interval '24 hours')>statement_timestamp()))
 and not exists(select from public.exhibitions e where e.exhibition_id=w.upload_exhibition_id
      and coalesce(e.event_ends_at,e.event_at+interval '24 hours')>statement_timestamp());
revoke all on inkfig_internal.ended_media from public,anon,authenticated;
grant select on inkfig_internal.ended_media to service_role;

-- Snapshot before FK cascades. Only exhibition-owned files with no surviving
-- links can be queued. Preserve independently published legacy posts.
create function inkfig_internal.retire_exhibition() returns trigger
language plpgsql set search_path=pg_catalog,public as $$
begin
  insert into inkfig_internal.deleted_exhibitions
    (exhibition_id,name,actor,history,submissions,banner_path,logo_path)
  values(old.exhibition_id,old.name,nullif(current_setting('inkfig.deleting_actor',true),'')::uuid,
    coalesce((select jsonb_agg(to_jsonb(h)) from exhibition_submission_history h where h.exhibition_id=old.exhibition_id),'[]'),
    coalesce((select jsonb_agg(to_jsonb(s)) from exhibition_submissions s where s.exhibition_id=old.exhibition_id),'[]'),
    old.banner_path,old.logo_path);
  insert into inkfig_internal.exhibition_media_deletions
    (work_id,owner_user_id,storage_path,storage_bucket,cause)
  select w.work_id,w.owner_user_id,w.storage_path,w.storage_bucket,'exhibition'
  from works w
  where (w.upload_exhibition_id=old.exhibition_id or
        (w.upload_exhibition_id is null and w.storage_bucket in ('works-review','inkfig-video-staging')
         and (exists(select from exhibition_submissions s where s.exhibition_id=old.exhibition_id and s.work_id=w.work_id)
           or exists(select from exhibition_submission_history h where h.exhibition_id=old.exhibition_id and h.work_id=w.work_id))))
    and not exists(select from exhibition_submissions s where s.work_id=w.work_id and s.exhibition_id<>old.exhibition_id)
    and not exists(select from works other where other.storage_path=w.storage_path and other.work_id<>w.work_id)
  on conflict do nothing;
  return old;
end $$;
revoke all on function inkfig_internal.retire_exhibition() from public,anon,authenticated;
create trigger archive_exhibition before delete on public.exhibitions
for each row execute function inkfig_internal.retire_exhibition();
