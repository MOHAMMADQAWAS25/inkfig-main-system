-- Keep the old title catalog intact for rollback. New reads exclude work_id rows.
set local lock_timeout = '3s';
set local search_path = pg_catalog, public, extensions;
create table inkfig_internal.search_policy (
    singleton boolean primary key default true check (singleton),
    required_users smallint not null default 1 check (required_users between 1 and 100),
    min_age_hours integer not null default 24 check (min_age_hours >= 0),
    daily_limit integer not null default 10 check (daily_limit between 1 and 100),
    enabled boolean not null default true
);
insert into inkfig_internal.search_policy default values;

create table inkfig_internal.search_candidates (
    phrase_key text collate "C" primary key,
    phrase text not null check (inkfig_internal.search_key(phrase)=phrase_key),
    state text not null check (state in ('pending','active','curated','hidden','blocked')),
    work_ids uuid[] not null default '{}',
    seed_tag text references public.tags(key) on delete set null on update cascade,
    artist_only boolean not null default false,
    updated_at timestamptz not null default now()
);
create index search_candidates_pending on inkfig_internal.search_candidates(updated_at) where state='pending';
create table inkfig_internal.search_votes (
    phrase_key text references inkfig_internal.search_candidates on delete cascade,
    voter bytea not null,
    expires_at timestamptz not null default now()+interval '30 days',
    primary key(phrase_key,voter)
);
create index search_votes_expiry on inkfig_internal.search_votes(expires_at);
-- Independent blinded replay tokens cannot be joined to voters or to a phrase.
create table inkfig_internal.search_limits (
    digest bytea primary key, hits int not null default 1, expires_at timestamptz not null
);
create index search_limits_expiry on inkfig_internal.search_limits(expires_at);
alter table inkfig_internal.search_suggestions
    add column candidate_key text collate "C" unique references inkfig_internal.search_candidates on delete cascade,
    drop constraint search_suggestions_check,
    add constraint search_suggestions_source check(num_nonnulls(work_id,tag_key,candidate_key)=1);
do $$
declare tbl text;
begin
    foreach tbl in array array['search_candidates','search_votes','search_limits','search_policy'] loop
        execute format('revoke all on inkfig_internal.%I from public, anon, authenticated',tbl);
        execute format('alter table inkfig_internal.%I enable row level security',tbl);
        execute format('grant select,insert,update,delete on inkfig_internal.%I to service_role',tbl);
    end loop;
end $$;
