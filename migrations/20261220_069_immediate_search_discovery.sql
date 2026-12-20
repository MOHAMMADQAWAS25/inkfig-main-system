-- A verified, active account can contribute from its first successful search.
-- Keep the configurable policy, quota, user threshold and existing catalog.
set local lock_timeout = '3s';
alter table inkfig_internal.search_policy alter column min_age_hours set default 0;
update inkfig_internal.search_policy set min_age_hours = 0 where singleton;

-- Check exact profile names without scanning every profile for each new phrase.
create index user_profiles_suggestion_name_idx
    on public.user_profiles (inkfig_internal.search_key(full_name));
