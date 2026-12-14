-- Original decisions remain on the submission. Removal ends participation only.
alter table public.exhibition_submissions
    drop constraint exhibition_submissions_status_check,
    add constraint exhibition_submissions_status_check
    check (status in ('pending','approved','rejected','removed'));

create table public.exhibition_submission_history (
    history_id bigint generated always as identity primary key,
    exhibition_id uuid not null references public.exhibitions on delete cascade,
    submission_id uuid not null,
    work_id uuid not null,
    participant_id uuid not null,
    actor_id uuid,
    work_title text not null,
    action text not null check (action in (
        'submission_approved','submission_rejected','withdrawal_approved',
        'withdrawal_rejected','work_removed'
    )),
    reason text,
    request_reason text,
    created_at timestamptz not null default clock_timestamp()
);
alter table public.exhibition_submission_history enable row level security;
revoke all on public.exhibition_submission_history from anon, authenticated;
grant select, insert on public.exhibition_submission_history to service_role;
grant usage on sequence public.exhibition_submission_history_history_id_seq to service_role;
create index exhibition_history_page on public.exhibition_submission_history
    (exhibition_id, created_at desc, history_id desc);
create index exhibition_history_submission on public.exhibition_submission_history(submission_id);
create unique index exhibition_history_final_decision on public.exhibition_submission_history(submission_id)
    where action in ('submission_approved','submission_rejected');
create unique index exhibition_history_final_removal on public.exhibition_submission_history(submission_id)
    where action in ('work_removed','withdrawal_approved');

-- Import only verifiable decisions. Never manufacture a review time or reviewer.
insert into public.exhibition_submission_history
    (exhibition_id,submission_id,work_id,participant_id,actor_id,work_title,action,reason,created_at)
select s.exhibition_id,s.submission_id,s.work_id,s.user_id,s.reviewer_user_id,w.title,
       'submission_' || s.status,s.rejection_reason,s.reviewed_at
from public.exhibition_submissions s join public.works w using(work_id)
where s.status in ('approved','rejected') and s.reviewed_at is not null;

insert into public.exhibition_submission_history
    (exhibition_id,submission_id,work_id,participant_id,actor_id,work_title,action,reason,request_reason,created_at)
select a.exhibition_id,a.submission_id,a.work_id,a.user_id,a.reviewer_user_id,w.title,
       'withdrawal_' || a.decision,a.review_reason,a.reason,a.reviewed_at
from public.exhibition_withdrawal_audits a join public.works w using(work_id)
where a.user_id is not null;

alter table public.notifications drop constraint notifications_event_type_check,
    add constraint notifications_event_type_check check (event_type in (
        'follow','like','save','submission_approved','submission_rejected',
        'withdrawal_approved','withdrawal_rejected','work_deleted','submission_removed'
    ));
