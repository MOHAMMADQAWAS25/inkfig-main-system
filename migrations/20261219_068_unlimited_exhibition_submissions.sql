-- Keep eligibility and per-exhibition email verification independent of entry count.
set local lock_timeout = '5s';
create or replace function inkfig_internal.submission_denial(uid uuid, eid uuid, source_id uuid)
returns text language sql stable set search_path = pg_catalog, public as $$
select case
    when not exists (
        select 1 from public.user_accounts a where a.user_id=uid and a.is_active
        and a.account_status='active' and a.email_verified_at is not null
        and lower(btrim(a.email)) ~ '^[0-9]{8}@students[.]hebron[.]edu$'
    ) or (select count(distinct p.permission_code) from public.user_roles r
        join public.role_permissions p using(role_code) where r.user_id=uid
        and p.permission_code in ('works.upload','exhibitions.participate')) <> 2 then 'not_eligible'
    when not exists (select 1 from public.exhibitions e where e.exhibition_id=eid
        and e.participation_opens_at<=statement_timestamp()
        and statement_timestamp()<least(e.participation_closes_at,e.event_at)) then 'closed'
    when exists (select 1 from public.user_accounts a where a.user_id=uid and a.participation_blocked
        and coalesce(inkfig_internal.block_until(uid,'participation'),'infinity')>statement_timestamp())
        or exists (select 1 from public.exhibition_blocks b where b.user_id=uid and b.exhibition_id=eid
        and coalesce(inkfig_internal.block_until(uid,'single',eid),'infinity')>statement_timestamp()) then 'blocked'
    when exists (select 1 from public.exhibitions e where e.exhibition_id=eid and e.allowed_colleges is not null
        and not exists (select 1 from public.user_profiles p where p.user_id=uid and p.college=any(e.allowed_colleges))) then 'college'
    when source_id is not null and not exists (
        select 1 from public.exhibition_submissions s join public.works w on w.work_id=s.work_id
        where s.user_id=uid and w.owner_user_id=uid and w.status='published'
        and s.exhibition_id=eid and s.submission_id=source_id and s.status='rejected' and s.allow_resubmission
        and not exists (select 1 from public.exhibition_submissions child where child.resubmitted_from_id=source_id)
    ) then 'resubmission'
end
$$;
revoke all on function inkfig_internal.submission_denial(uuid,uuid,uuid) from public, anon, authenticated;
