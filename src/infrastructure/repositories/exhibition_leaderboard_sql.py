from src.infrastructure.repositories.exhibition_media import exhibition_media_sql
from src.infrastructure.repositories.exhibition_rating_sql import bayesian_rating_sql, counted_vote_sql


def leaderboard_sql() -> str:
    # Rank the complete eligible set before limiting. Inner rating join excludes
    # unrated works, including works whose votes all stopped being eligible.
    return f"""
    with scores as (
      select f.work_id, f.created_at, f.average, f.vote_count, f.leaderboard_score
      from inkfig_internal.final_scores f where f.exhibition_id=:id
        and (cast(:type_id as uuid) is null or cast(:type_id as uuid) in (f.type_id,f.secondary_type_id))
      union all
      select s.work_id, s.created_at, avg(r.score) average, count(*) vote_count,
             {bayesian_rating_sql()} leaderboard_score
      from exhibition_submissions s
      join exhibitions event on event.exhibition_id=s.exhibition_id
      join inkfig_internal.visible_works artwork on artwork.work_id=s.work_id
      join user_accounts owner on owner.user_id=artwork.owner_user_id
      join user_accounts participant on participant.user_id=s.user_id
      join exhibition_ratings r on r.exhibition_id=s.exhibition_id and r.work_id=s.work_id
      join user_accounts voter on voter.user_id=r.user_id
      where not exists(select 1 from inkfig_internal.final_boards where exhibition_id=:id)
        and s.exhibition_id=:id and s.status='approved' and event.event_at<=statement_timestamp()
        and (cast(:type_id as uuid) is null
             or cast(:type_id as uuid) in (artwork.type_id, artwork.secondary_type_id))
        and artwork.status='published' and owner.account_status='active' and owner.is_active=true
        and participant.account_status='active' and participant.is_active=true
        and not exists(select 1 from full_exhibition_blocks b
                       where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
        and {counted_vote_sql()}
      group by s.work_id,s.created_at
    ), ranked as (
      select *,rank() over(order by leaderboard_score desc) rank from scores
    ), page as (
      select * from ranked order by leaderboard_score desc,created_at,work_id
      limit :limit offset :cursor
    )
    select statement_timestamp() fetched_at,
      e.event_at<=statement_timestamp() started,
      e.event_at<=statement_timestamp() and statement_timestamp()<e.event_ends_at voting_open,
      (select count(*) from ranked) total,
      page.rank,page.work_id,page.average,page.vote_count,page.leaderboard_score,w.title,w.storage_path,w.media,w.video_duration_ms,
      {exhibition_media_sql("w.work_id", "e.exhibition_id")} watermark_prefix,
      p.full_name artist_name,p.avatar_object_path,
      t.name_en type_name_en,t.name_ar type_name_ar
    from exhibitions e left join page on true
    left join inkfig_internal.visible_works w on w.work_id=page.work_id
      and exists(select 1 from exhibition_submissions live join user_accounts artist on artist.user_id=live.user_id
                 where live.exhibition_id=e.exhibition_id and live.work_id=page.work_id and live.status='approved'
                   and artist.is_active=true and artist.account_status='active'
                   and not exists(select 1 from full_exhibition_blocks b
                       where b.exhibition_id=e.exhibition_id and b.user_id=live.user_id))
    left join user_profiles p on p.user_id=w.owner_user_id
    left join work_types t on t.type_id=w.type_id
    where e.exhibition_id=:id
    order by page.leaderboard_score desc,page.created_at,page.work_id
    """
