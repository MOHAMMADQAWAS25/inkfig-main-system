alter table public.work_deletion_audits
    drop constraint work_deletion_audits_reason_check,
    add constraint work_deletion_audits_reason_check
        check (char_length(reason) between 3 and 255) not valid;
