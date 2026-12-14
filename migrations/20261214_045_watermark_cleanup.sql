-- Only private derivative prefixes. Keep the old render intact until the new
-- files are ready. A failed upload or cleanup remains discoverable on retry.
alter table public.exhibition_media add column cleanup_prefix text
    check (cleanup_prefix is null or cleanup_prefix <> object_prefix);
