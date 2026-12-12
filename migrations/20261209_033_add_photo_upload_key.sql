ALTER TABLE public.works ADD COLUMN photo_upload_key uuid;

CREATE UNIQUE INDEX uq_works_owner_photo_upload_key
    ON public.works (owner_user_id, photo_upload_key)
    WHERE photo_upload_key IS NOT NULL;
