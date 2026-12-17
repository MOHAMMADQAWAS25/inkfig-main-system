-- Derived catalog only. Never seed from personal history or free-form queries.
set local lock_timeout = '3s';
set local search_path = pg_catalog, public, extensions;
create extension if not exists pg_trgm;

create function inkfig_internal.search_key(value text) returns text
language sql immutable strict parallel safe as $$
  select lower(btrim(regexp_replace(
    translate(normalize(value, NFKC), 'أإآٱىـًٌٍَُِّْٰ', 'ااااي'),
    '[[:space:]]+', ' ', 'g')))
$$;

create table inkfig_internal.search_suggestions (
    id bigint generated always as identity primary key,
    tag_key text references public.tags(key) on delete cascade on update cascade,
    work_id uuid references public.works(work_id) on delete cascade,
    phrase text not null,
    normalized_phrase text collate "C" generated always as (inkfig_internal.search_key(phrase)) stored,
    language text not null check (language in ('en','ar')),
    is_active boolean not null default true,
    empty_streak integer not null default 0,
    search_count bigint not null default 0,
    successful_search_count bigint not null default 0,
    recent_weight double precision not null default 0,
    last_searched_at timestamptz,
    check (num_nonnulls(work_id, tag_key) = 1),
    unique(work_id),
    unique(tag_key, phrase)
);
create index search_suggestions_prefix_idx on inkfig_internal.search_suggestions
    (normalized_phrase, id) where is_active;
create index search_suggestions_typo_idx on inkfig_internal.search_suggestions
    using gin (normalized_phrase gin_trgm_ops) where is_active;
-- Single-use, short-lived interaction receipts. No account identifiers or raw queries.
create table inkfig_internal.search_receipts (
    receipt uuid primary key,
    suggestion_id bigint not null references inkfig_internal.search_suggestions(id) on delete cascade,
    expires_at timestamptz not null default now() + interval '15 minutes'
);
create index search_receipts_expiry_idx on inkfig_internal.search_receipts(expires_at);
create index search_receipts_suggestion_idx on inkfig_internal.search_receipts(suggestion_id);
revoke all on inkfig_internal.search_suggestions, inkfig_internal.search_receipts from public, anon, authenticated;
alter table inkfig_internal.search_suggestions enable row level security;
alter table inkfig_internal.search_receipts enable row level security;
grant select,insert,update,delete on inkfig_internal.search_suggestions,inkfig_internal.search_receipts to service_role;

create function inkfig_internal.suggestible_title(value text) returns boolean
language sql immutable strict parallel safe as $$
  select length(btrim(value)) between 3 and 60
     and value ~ '[a-zA-Zء-ي]'
     and value !~ '[^a-zA-Zء-يً-ْ 0-9''-]'
     and value !~ '[0-9].*[0-9].*[0-9].*[0-9].*[0-9]'
     and value !~* '(https?|www|porn|xxx|sex|nude|fuck|pussy|dick|onlyfans|جنس|اباح|إباح|عارية)'
$$;

-- Keep catalog maintenance transactional with changes to titles, status and tag labels.
-- Publication time, moderation and account visibility are always checked again on read.
create function inkfig_internal.sync_search_catalog() returns trigger
language plpgsql set search_path = pg_catalog, inkfig_internal as $$
begin
    if tg_table_name = 'works' then
        if tg_op = 'UPDATE' and old.title is not distinct from new.title and old.status = new.status then
            return new;
        end if;
        delete from search_suggestions where work_id = new.work_id;
        if new.status = 'published' and suggestible_title(new.title) then
            insert into search_suggestions(work_id, phrase, language)
            values(new.work_id, btrim(new.title), case when new.title ~ '[ء-ي]' then 'ar' else 'en' end);
        end if;
    else
        if tg_op = 'UPDATE' and old.name_en = new.name_en and old.name_ar = new.name_ar then
            return new;
        end if;
        delete from search_suggestions where tag_key = new.key;
        insert into search_suggestions(tag_key, phrase, language)
        values(new.key,new.name_en,'en'),(new.key,new.name_ar,'ar') on conflict do nothing;
    end if;
    return new;
end
$$;
create trigger works_search_catalog after insert or update of title,status on public.works
    for each row execute function inkfig_internal.sync_search_catalog();
create trigger tags_search_catalog after insert or update of name_en,name_ar on public.tags
    for each row execute function inkfig_internal.sync_search_catalog();

insert into inkfig_internal.search_suggestions(tag_key, phrase, language)
select key,name_en,'en' from public.tags union all select key,name_ar,'ar' from public.tags
on conflict do nothing;
insert into inkfig_internal.search_suggestions(work_id, phrase, language)
select work_id,btrim(title),case when title ~ '[ء-ي]' then 'ar' else 'en' end
from public.works where status = 'published' and inkfig_internal.suggestible_title(title)
on conflict do nothing;
analyze inkfig_internal.search_suggestions;
