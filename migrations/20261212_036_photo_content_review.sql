insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('works-review', 'works-review', false, 10485760, array['image/jpeg','image/png','image/webp','image/gif'])
on conflict (id) do update set public = false;

-- Moderators who submitted their own work still receive the review decision.
alter table public.notifications drop constraint if exists notifications_no_self;
alter table public.notifications add constraint notifications_no_self check (
    recipient_user_id <> actor_user_id or
    (event_type = 'work_deleted' and decision_key is not null and decision_key like 'content_review:%')
);

create table public.work_content_reviews (
    work_id uuid primary key,
    owner_user_id uuid not null references public.user_accounts(user_id) on delete cascade,
    title text not null,
    scope text not null check (scope in ('public', 'exhibition')),
    flagged_captions jsonb not null check (jsonb_typeof(flagged_captions) = 'object' and flagged_captions <> '{}'::jsonb),
    status text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
    created_at timestamptz not null default now(),
    reviewed_at timestamptz,
    reviewer_id uuid references public.user_accounts(user_id) on delete set null,
    check ((status = 'pending') = (reviewed_at is null))
);
alter table public.work_content_reviews enable row level security;
revoke all on table public.work_content_reviews from anon, authenticated, public;
create index work_content_reviews_public_queue_idx on public.work_content_reviews
    (status, created_at desc, work_id) where scope = 'public';
