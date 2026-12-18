-- Keep media and lineage. Retired attempts consume no participation slots.
alter table public.exhibition_submissions
  drop constraint exhibition_submissions_status_check,
  add constraint exhibition_submissions_status_check check
    (status in ('pending','approved','rejected','removed','withdrawn','expired'));
alter table public.exhibition_submission_history
  drop constraint exhibition_submission_history_action_check,
  add constraint exhibition_submission_history_action_check check (action in
    ('submission_approved','submission_rejected','withdrawal_approved',
     'withdrawal_rejected','work_removed','expired','withdrawn'));
create unique index withdrawn_once on public.exhibition_submission_history(submission_id)
  where action='withdrawn';

-- The existing board freeze is the authoritative close event. The score snapshot
-- includes only approved entries. Never change a pending withdrawal of an approved work.
create function inkfig_internal.close_pending_entries(event_id uuid, cutoff timestamptz)
returns void language sql set search_path=pg_catalog,public as $$
  with closed as (
    update public.exhibition_submissions set status='expired'
    where exhibition_id=event_id and status='pending'
    returning exhibition_id,submission_id,work_id,user_id
  )
  insert into public.exhibition_submission_history
    (exhibition_id,submission_id,work_id,participant_id,work_title,action,created_at)
  select c.exhibition_id,c.submission_id,c.work_id,c.user_id,w.title,'expired',cutoff
  from closed c join public.works w using(work_id)
  on conflict do nothing
$$;
revoke all on function inkfig_internal.close_pending_entries(uuid,timestamptz) from public,anon,authenticated;
grant execute on function inkfig_internal.close_pending_entries(uuid,timestamptz) to service_role;

create function inkfig_internal.close_board_entries() returns trigger
language plpgsql set search_path=pg_catalog,public as $$
begin
  perform inkfig_internal.close_pending_entries(new.exhibition_id,new.closed_at);
  return new;
end $$;
revoke all on function inkfig_internal.close_board_entries() from public,anon,authenticated;
create trigger close_board_entries after insert on inkfig_internal.final_boards
  for each row execute function inkfig_internal.close_board_entries();

select inkfig_internal.close_pending_entries(b.exhibition_id,b.closed_at)
from inkfig_internal.final_boards b where exists (
  select from public.exhibition_submissions s where s.exhibition_id=b.exhibition_id and s.status='pending'
);
