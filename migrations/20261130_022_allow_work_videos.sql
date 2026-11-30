update storage.buckets
set allowed_mime_types = array(
    select distinct unnest(allowed_mime_types || array['video/mp4', 'video/webm'])
)
where id = 'works' and allowed_mime_types is not null;
