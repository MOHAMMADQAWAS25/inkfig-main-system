alter table public.work_tags
    add column similarity_score double precision check (similarity_score between -1 and 1),
    add column tag_share double precision check (tag_share > 0 and tag_share <= 1);

with scores as (
    select wt.work_id, wt.tag_key,
           1 - (image.embedding operator(extensions.<=>) tag.embedding) as similarity
    from public.work_tags wt
    left join public.work_embeddings image on image.work_id = wt.work_id
    left join public.tag_embeddings tag
        on tag.tag_key = wt.tag_key and tag.model_name = image.model_name
), valid_scores as (
    select work_id, tag_key,
           case when similarity between -1 and 1 then similarity end as similarity
    from scores
), weights as (
    select *,
           count(*) over artwork as tag_count,
           count(similarity) over artwork as score_count,
           sum(greatest(0, similarity)) over artwork as total
    from valid_scores
    window artwork as (partition by work_id)
)
update public.work_tags as assignment
set similarity_score = weights.similarity,
    tag_share = case when weights.tag_count = weights.score_count and weights.total > 0
        then 0.5 / weights.tag_count + 0.5 * greatest(0, weights.similarity) / weights.total
        else 1.0 / weights.tag_count end
from weights
where assignment.work_id = weights.work_id and assignment.tag_key = weights.tag_key;

-- Null shares remain supported during rolling upgrades from the previous writer.


create table public.home_feed_snapshots (
    snapshot_id uuid primary key,
    viewer_id uuid not null references public.user_accounts(user_id) on delete cascade,
    type_code text,
    as_of timestamptz not null,
    expires_at timestamptz not null,
    work_ids uuid[] not null check (cardinality(work_ids) between 1 and 200),
    check (expires_at > as_of)
);

create index home_feed_snapshots_expiry_idx on public.home_feed_snapshots(expires_at);
create index home_feed_snapshots_viewer_idx on public.home_feed_snapshots(viewer_id);
alter table public.home_feed_snapshots enable row level security;
revoke all on public.home_feed_snapshots from anon, authenticated;
grant select, insert, delete on public.home_feed_snapshots to service_role;
