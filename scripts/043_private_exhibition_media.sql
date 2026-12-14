-- Applied manually before release, outside the automatic migration runner.
alter table public.exhibitions add column if not exists r2_banner_widths integer[];
-- Legacy assignments and withdrawn links must never become regular posts again.
create index if not exists exhibition_history_work on public.exhibition_submission_history(work_id);

create or replace view inkfig_internal.regular_work_ids with (security_invoker = true) as
select w.work_id
from public.works w
where w.upload_exhibition_id is null
  and w.storage_bucket not in ('works-review', 'inkfig-video-staging')
  and not exists (select 1 from public.exhibition_submissions s where s.work_id=w.work_id)
  and not exists (select 1 from public.exhibition_submission_history h where h.work_id=w.work_id);
grant select on inkfig_internal.regular_work_ids to service_role;

create or replace view inkfig_internal.visible_works with (security_invoker = true) as
select w.* from public.works w
where w.status = 'published' and (
    exists (select 1 from inkfig_internal.regular_work_ids regular where regular.work_id=w.work_id)
    or exists (
      select 1 from public.exhibition_submissions s
      join public.exhibitions e on e.exhibition_id = s.exhibition_id
      where s.work_id = w.work_id and s.user_id = w.owner_user_id
        and (w.upload_exhibition_id is null or s.exhibition_id=w.upload_exhibition_id)
        and s.status = 'approved' and e.event_at <= statement_timestamp()
        and not exists (select 1 from public.exhibition_blocks b
                        where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
    )
);
