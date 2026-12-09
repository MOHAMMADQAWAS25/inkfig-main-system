alter table public.works add column if not exists upload_exhibition_id uuid;

comment on column public.works.upload_exhibition_id is
    'Exhibition selected when upload began. Retain the ID if the exhibition is deleted so an unfinished submission cannot become a regular post.';
