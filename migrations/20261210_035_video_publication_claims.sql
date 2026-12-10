CREATE TABLE public.video_publication_claims (
    work_id uuid PRIMARY KEY REFERENCES public.works(work_id) ON DELETE CASCADE,
    token uuid NOT NULL,
    expires_at timestamptz NOT NULL,
    source_sha256 text,
    model_name text,
    embedding jsonb
);

ALTER TABLE public.video_publication_claims ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.video_publication_claims FROM PUBLIC, anon, authenticated;
