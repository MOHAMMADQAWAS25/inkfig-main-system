CREATE TABLE public.photo_processing_claims (
    work_id uuid NOT NULL REFERENCES public.works(work_id) ON DELETE CASCADE,
    stage text NOT NULL CHECK (stage IN ('publish', 'index')),
    token uuid NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY (work_id, stage)
);

ALTER TABLE public.photo_processing_claims ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.photo_processing_claims FROM PUBLIC, anon, authenticated;
