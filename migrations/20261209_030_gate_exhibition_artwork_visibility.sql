create schema if not exists inkfig_internal;
revoke all on schema inkfig_internal from public;

create or replace view inkfig_internal.visible_works with (security_invoker = true) as
select w.*
from public.works w
where w.status = 'published'
  and (
    w.upload_exhibition_id is null
    or exists (
      select 1
      from public.exhibition_submissions s
      join public.exhibitions e on e.exhibition_id = s.exhibition_id
      where s.exhibition_id = w.upload_exhibition_id
        and s.work_id = w.work_id
        and s.user_id = w.owner_user_id
        and s.status = 'approved'
        and e.event_at <= statement_timestamp()
        and not exists (
          select 1 from public.exhibition_blocks b
          where b.exhibition_id = s.exhibition_id and b.user_id = s.user_id
        )
    )
  );
