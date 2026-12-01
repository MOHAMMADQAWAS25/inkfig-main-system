-- Existing ready copies remain visible while the worker refreshes their artwork.
alter table public.exhibition_media
    add column render_version smallint not null default 1;
