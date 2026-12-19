-- Private, per-student, per-event verification. No change to existing submissions.
set local lock_timeout = '5s';
create table inkfig_internal.exhibition_participation_verifications (
    user_id uuid not null references public.user_accounts(user_id) on delete cascade,
    exhibition_id uuid not null references public.exhibitions(exhibition_id) on delete cascade,
    email_fingerprint bytea not null,
    verified_at timestamptz not null default now(),
    primary key (user_id, exhibition_id)
);
create table inkfig_internal.exhibition_participation_codes (
    user_id uuid not null references public.user_accounts(user_id) on delete cascade,
    exhibition_id uuid not null references public.exhibitions(exhibition_id) on delete cascade,
    email_fingerprint bytea not null,
    code_hash text not null,
    expires_at timestamptz not null,
    attempts integer not null default 0 check (attempts >= 0),
    primary key (user_id, exhibition_id)
);
create index exhibition_verified_event_idx on inkfig_internal.exhibition_participation_verifications(exhibition_id);
create index exhibition_code_event_idx on inkfig_internal.exhibition_participation_codes(exhibition_id);
alter table inkfig_internal.exhibition_participation_verifications enable row level security;
alter table inkfig_internal.exhibition_participation_codes enable row level security;
revoke all on inkfig_internal.exhibition_participation_verifications,
    inkfig_internal.exhibition_participation_codes from public, anon, authenticated;

create function inkfig_internal.participation_fingerprint(uid uuid, address text, confirmed timestamptz)
returns bytea language sql stable strict set search_path = pg_catalog as $$
    select sha256(convert_to(uid::text || ':' || lower(btrim(address)) || ':' || extract(epoch from confirmed)::text,'UTF8'))
$$;
revoke all on function inkfig_internal.participation_fingerprint(uuid,text,timestamptz) from public, anon, authenticated;

-- Eligibility comes before looking up a challenge or verification. This is the
-- preflight for the identity API. The main API locks and checks again on write.
create function inkfig_internal.submission_denial(uid uuid, eid uuid, source_id uuid)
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
    when (select count(*) from public.exhibition_submissions s where s.user_id=uid and s.exhibition_id=eid
        and s.status in ('pending','approved'))>=10 then 'capacity'
    when source_id is not null and not exists (
        select 1 from public.exhibition_submissions s join public.works w on w.work_id=s.work_id
        where s.user_id=uid and w.owner_user_id=uid and w.status='published'
        and s.exhibition_id=eid and s.submission_id=source_id and s.status='rejected' and s.allow_resubmission
        and not exists (select 1 from public.exhibition_submissions child where child.resubmitted_from_id=source_id)
    ) then 'resubmission'
end
$$;
revoke all on function inkfig_internal.submission_denial(uuid,uuid,uuid) from public, anon, authenticated;
