alter table public.work_content_reviews
    add column video_timestamp_ms integer check (video_timestamp_ms between 0 and 20000);

alter table public.video_publication_claims add column moderation_result jsonb;

create table public.work_video_frame_embeddings (
    work_id uuid not null references public.works(work_id) on delete cascade,
    timestamp_ms integer not null check (timestamp_ms between 0 and 20000),
    model_name text not null,
    embedding extensions.vector(1024) not null,
    primary key (work_id, timestamp_ms)
);
alter table public.work_video_frame_embeddings enable row level security;
revoke all on public.work_video_frame_embeddings from public, anon, authenticated;

update storage.buckets
set allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'video/mp4', 'video/webm']
where id = 'works-review' and public = false;
