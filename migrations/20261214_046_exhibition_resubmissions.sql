-- Keep each decision on its own submission. A draft does not reserve a retry.
alter table public.exhibition_submissions
    add column resubmitted_from_id uuid references public.exhibition_submissions(submission_id) on delete set null,
    add column attempt_number integer not null default 1 check (attempt_number > 0),
    add column media_replaced boolean not null default false,
    add constraint submission_not_own_parent check (submission_id <> resubmitted_from_id);
create unique index uq_exhibition_submission_child on public.exhibition_submissions(resubmitted_from_id)
    where resubmitted_from_id is not null;

-- A replacement may spend several requests in the upload pipeline. Keep the
-- source id even if the parent disappears so finalization fails closed.
alter table public.works add column resubmission_source_id uuid,
    add constraint resubmission_requires_exhibition check
        (resubmission_source_id is null or upload_exhibition_id is not null);
