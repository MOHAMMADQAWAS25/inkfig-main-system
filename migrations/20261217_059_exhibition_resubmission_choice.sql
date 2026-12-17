-- Preserve the previous policy for decisions made before this change.
alter table public.exhibition_submissions
    add column allow_resubmission boolean not null default false;

update public.exhibition_submissions
set allow_resubmission = true
where status = 'rejected';
