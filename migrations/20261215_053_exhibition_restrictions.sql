-- Requires user migration 032. Old event blocks retain their full effect.
alter table public.exhibition_blocks add column level text not null default 'full'
  check (level in ('full','participation'));
create index exhibition_blocks_by_user on public.exhibition_blocks(user_id,exhibition_id);
create index full_participants on public.user_accounts(user_id) where participation_full;
create view public.full_exhibition_blocks with (security_invoker=true) as
  select exhibition_id,user_id from public.exhibition_blocks where level='full'
    and coalesce(inkfig_internal.block_until(user_id,'single',exhibition_id),'infinity')>statement_timestamp()
  union all
  select e.exhibition_id,a.user_id from public.user_accounts a cross join public.exhibitions e
  where a.participation_full
    and coalesce(inkfig_internal.block_until(a.user_id,'participation'),'infinity')>statement_timestamp();
revoke all on public.full_exhibition_blocks from public,anon,authenticated;
grant select on public.full_exhibition_blocks to service_role;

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
        and not exists (select 1 from public.full_exhibition_blocks b
                        where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
    )
);
-- The marker also freezes empty exhibitions. No user, work or submission cascade can erase a result.
create table inkfig_internal.final_boards (
  exhibition_id uuid primary key, closed_at timestamptz not null,
  captured_at timestamptz not null default clock_timestamp(), legacy boolean not null
);
create table inkfig_internal.final_scores (
  exhibition_id uuid not null references inkfig_internal.final_boards,
  work_id uuid not null, created_at timestamptz not null, type_id uuid, secondary_type_id uuid,
  average numeric not null, vote_count bigint not null, leaderboard_score numeric not null,
  position bigint not null, primary key(exhibition_id,work_id)
);
revoke all on inkfig_internal.final_boards,inkfig_internal.final_scores from public,anon,authenticated;
grant select,insert on inkfig_internal.final_boards,inkfig_internal.final_scores to service_role;
alter table public.exhibition_submission_history drop constraint exhibition_submission_history_action_check,
  add constraint exhibition_submission_history_action_check check (action in (
   'submission_approved','submission_rejected','withdrawal_approved','withdrawal_rejected','work_removed','expired'));
create unique index expired_once on public.exhibition_submission_history(submission_id) where action='expired';

-- Capture at close even if the first read comes after a timer runs out.
create function inkfig_internal.full_at(target uuid, event_id uuid, cutoff timestamptz)
returns boolean language sql stable set search_path=pg_catalog,public as $$
  select exists(select 1 from exhibition_blocks where user_id=target and exhibition_id=event_id
                and level='full' and coalesce(inkfig_internal.block_until(target,'single',event_id),'infinity')>cutoff)
      or exists(select 1 from user_accounts where user_id=target and participation_full
                and coalesce(inkfig_internal.block_until(target,'participation'),'infinity')>cutoff)
$$;
revoke all on function inkfig_internal.full_at(uuid,uuid,timestamptz) from public,anon,authenticated;
grant execute on function inkfig_internal.full_at(uuid,uuid,timestamptz) to service_role;

-- Capture before the first post-close mutation, even if no one visits the leaderboard.
create function inkfig_internal.freeze_boards(legacy_run boolean default false) returns void
language plpgsql set search_path=pg_catalog,public as $$
declare board record;
begin
  for board in
    insert into inkfig_internal.final_boards(exhibition_id,closed_at,legacy)
    select e.exhibition_id,coalesce(e.event_ends_at,e.event_at+interval '24 hours'),legacy_run
    from public.exhibitions e
    where coalesce(e.event_ends_at,e.event_at+interval '24 hours')<=statement_timestamp()
      and not exists(select 1 from inkfig_internal.final_boards f where f.exhibition_id=e.exhibition_id)
    order by e.exhibition_id on conflict do nothing returning exhibition_id,closed_at
  loop
    insert into inkfig_internal.final_scores
    select board.exhibition_id,s.work_id,s.created_at,w.type_id,w.secondary_type_id,
      avg(r.score),count(*),(sum(r.score)+17.5)/(count(*)+5),
      rank() over(order by (sum(r.score)+17.5)/(count(*)+5) desc)
    from public.exhibition_submissions s join public.exhibitions e using(exhibition_id)
    join public.works w on w.work_id=s.work_id and w.status='published' and w.owner_user_id=s.user_id
      and (w.upload_exhibition_id is null or w.upload_exhibition_id=s.exhibition_id)
    join public.user_accounts a on a.user_id=w.owner_user_id
    join public.user_accounts participant on participant.user_id=s.user_id
    join public.exhibition_ratings r on r.exhibition_id=s.exhibition_id and r.work_id=s.work_id
    join public.user_accounts voter on voter.user_id=r.user_id
    where s.exhibition_id=board.exhibition_id and s.status='approved'
      and ((a.account_status='active' and a.is_active) or
        (a.account_status='admin_suspended' and inkfig_internal.block_until(a.user_id,'account')<=board.closed_at))
      and ((voter.account_status='active' and voter.is_active) or
        (voter.account_status='admin_suspended' and inkfig_internal.block_until(voter.user_id,'account')<=board.closed_at))
      and voter.email_verified_at is not null
      and r.user_id not in (w.owner_user_id,e.creator_user_id)
      and not inkfig_internal.full_at(s.user_id,s.exhibition_id,board.closed_at)
      and not inkfig_internal.full_at(r.user_id,s.exhibition_id,board.closed_at)
    group by s.work_id,s.created_at,w.type_id,w.secondary_type_id;

    -- Expiry is neither approval nor rejection. Outstanding withdrawals may still resume.
    insert into public.exhibition_submission_history
      (exhibition_id,submission_id,work_id,participant_id,work_title,action,created_at)
    select s.exhibition_id,s.submission_id,s.work_id,s.user_id,w.title,'expired',board.closed_at
    from public.exhibition_submissions s join public.works w using(work_id)
    where s.exhibition_id=board.exhibition_id and s.status='pending'
      and inkfig_internal.full_at(s.user_id,s.exhibition_id,board.closed_at)
    on conflict do nothing;
  end loop;
end $$;
revoke all on function inkfig_internal.freeze_boards(boolean) from public,anon,authenticated;
grant execute on function inkfig_internal.freeze_boards(boolean) to service_role;
create function inkfig_internal.before_ranking_change() returns trigger
language plpgsql set search_path=pg_catalog,public as $$
begin
  perform inkfig_internal.freeze_boards();
  return null;
end $$;

create trigger freeze_before_user_change before update of participation_full,is_active,account_status,email_verified_at or delete on public.user_accounts
  for each statement execute function inkfig_internal.before_ranking_change();
create trigger freeze_before_block before insert or update or delete on public.exhibition_blocks
  for each statement execute function inkfig_internal.before_ranking_change();
create trigger freeze_before_review before insert or update or delete on public.exhibition_submissions
  for each statement execute function inkfig_internal.before_ranking_change();
create trigger freeze_before_vote before insert or update or delete on public.exhibition_ratings
  for each statement execute function inkfig_internal.before_ranking_change();
create trigger freeze_before_artwork_change before update of status,type_id,secondary_type_id,owner_user_id,upload_exhibition_id or delete on public.works
  for each statement execute function inkfig_internal.before_ranking_change();
create trigger freeze_before_exhibition_change before update or delete on public.exhibitions
  for each statement execute function inkfig_internal.before_ranking_change();

select inkfig_internal.freeze_boards(true);
-- Lock the account before rechecking the timer. Stale jobs cannot clear a newer block.
create function inkfig_internal.expire_restriction(event uuid) returns uuid
language plpgsql set search_path=pg_catalog,public as $$
declare h inkfig_internal.restriction_history%rowtype; result uuid;
begin
  perform 1 from public.user_accounts where user_id=(
    select user_id from inkfig_internal.restriction_history where id=event
      and current_block and expires_at<=statement_timestamp()) for update;
  if not found then return null; end if;
  select * into h from inkfig_internal.restriction_history
    where id=event and current_block and expires_at<=statement_timestamp() for update;
  if not found then return null; end if;
  if h.scope='single' then
    delete from exhibition_blocks where exhibition_id=h.exhibition_id and user_id=h.user_id;
  elsif h.scope='participation' then
    update user_accounts set participation_full=false,participation_blocked=false,participation_reason=null,
      participation_updated_at=clock_timestamp(), participation_updated_by=null where user_id=h.user_id and participation_blocked;
  elsif h.scope='publishing' then
    update user_accounts set publishing_blocked=false,publishing_updated_at=clock_timestamp(),
      publishing_updated_by=null where user_id=h.user_id and publishing_blocked;
  elsif h.scope='reporting' then
    update user_accounts set reporting_blocked=false,reporting_restriction_updated_at=clock_timestamp(),
      reporting_restriction_updated_by=null where user_id=h.user_id and reporting_blocked;
  elsif h.scope='account' then
    update user_accounts set is_active=true,account_status='active',token_version=token_version+1,
      updated_at=clock_timestamp() where user_id=h.user_id and account_status='admin_suspended';
    if found then
      update user_profiles set is_active=true where user_id=h.user_id;
    end if;
  end if;
  if not found then
    update inkfig_internal.restriction_history set current_block=false where id=h.id;
    return null;
  end if;
  insert into inkfig_internal.restriction_history(user_id,actor_id,scope,exhibition_id,previous_level,new_level,automatic)
  values(h.user_id,h.actor_id,h.scope,h.exhibition_id,h.new_level,'none',true) returning id into result;
  return result;
end $$;
revoke all on function inkfig_internal.expire_restriction(uuid) from public,anon,authenticated;
grant execute on function inkfig_internal.expire_restriction(uuid) to service_role;
