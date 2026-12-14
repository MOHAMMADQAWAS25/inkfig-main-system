alter table public.works
    add column secondary_type_id uuid references public.work_types(type_id),
    add constraint works_distinct_categories check (secondary_type_id is distinct from type_id);

create index works_secondary_type_idx on public.works(secondary_type_id)
where secondary_type_id is not null;

-- Keep the existing visibility predicate and expose the new nullable category.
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
