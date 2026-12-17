from uuid import UUID

from sqlalchemy import text

from src.entities.repositories.suggestions import Suggestion
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.repositories.work_repository import work_category_filter


def candidate_query(prefix: str, viewer: UUID | None, category: str | None,
                    owner: UUID | None, fuzzy: bool) -> tuple[str, dict[str, object]]:
    args: dict[str, object] = {"prefix": prefix}
    scope = ""
    if owner:
        args["owner"] = owner
        scope += " and w.owner_user_id = :owner"
    if category:
        scope += " and " + work_category_filter(category, args)
    if fuzzy:
        match = "s.normalized_phrase % :prefix and similarity(s.normalized_phrase, :prefix) >= 0.35"
        quality = "similarity(s.normalized_phrase, :prefix)"
    else:
        # Explicit C-collated range stays indexable even on a generic prepared plan.
        args["upper"] = prefix[:-1] + chr(ord(prefix[-1]) + 1)
        match = "s.normalized_phrase >= :prefix and s.normalized_phrase < :upper"
        if prefix[0] in "ءابتثجحخدذرزسشصضطظعغفقكلمنهوي" and not prefix.startswith("ال"):
            args.update(article="ال" + prefix, article_end="ال" + str(args["upper"]))
            match = f"({match} or (s.normalized_phrase >= :article and s.normalized_phrase < :article_end))"
        quality = "0.8 + 0.2 * length(:prefix)::float / greatest(1, length(s.normalized_phrase))"
    preference_cte = ""
    preference = "0"
    if viewer:
        args["viewer"] = viewer
        preference_cte = """
        interactions as (
          (select work_id, 1 as points from public.work_likes where user_id=:viewer
           order by created_at desc limit 100)
          union all
          (select work_id, 3 as points from public.work_saves where user_id=:viewer
           order by created_at desc limit 100)
        ), preferences as (
          select wt.tag_key, sum(i.points * coalesce(wt.tag_share, 0.2)) as points
          from interactions i join public.work_tags wt using(work_id)
          join inkfig_internal.visible_works iw on iw.work_id=i.work_id
          join public.user_accounts ia on ia.user_id=iw.owner_user_id and ia.account_status='active'
          group by wt.tag_key
        ),"""
        preference = "coalesce((select least(1.0,p.points/6) from preferences p where p.tag_key=s.tag_key),0)"
    sql = f"""
      with {preference_cte}
      candidates as (
        select s.id, s.phrase, s.normalized_phrase,
               (s.recent_weight * exp(-greatest(0,extract(epoch from now()-s.last_searched_at))/604800)) as trend,
               0.40 * ({quality})
               + 0.15 * least(1.0, ln(1+s.search_count)/ln(101))
               + 0.10 * (s.successful_search_count::float / (s.search_count+3))
               + 0.10 * ({preference}) as base
        from inkfig_internal.search_suggestions s
        where s.is_active and s.empty_streak < 3 and {match} and length(s.phrase) between 3 and 60
          and exists (
            select 1 from (
                select s.work_id as work_id where s.work_id is not null
                union all
                select wt.work_id from public.work_tags wt where wt.tag_key=s.tag_key
            ) source
            join inkfig_internal.visible_works w on w.work_id=source.work_id
            join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
            join public.work_embeddings e on e.work_id=w.work_id
            join public.work_types t on t.type_id=w.type_id
            where w.status='published' {scope}
          )
      ), ranked as (
        select distinct on (normalized_phrase) phrase, trend >= 3 as trending,
               base + 0.05 * least(1.0,trend/10) as score
        from candidates order by normalized_phrase,score desc,id
      )
      select phrase, trending, score from ranked
      order by score desc, length(phrase), phrase limit 8
    """
    return sql, args


class SqlSuggestions:
    async def find(self, prefix: str, viewer: UUID | None, category: str | None,
                   owner: UUID | None, fuzzy: bool) -> list[Suggestion]:
        sql, params = candidate_query(prefix, viewer, category, owner, fuzzy)
        async with get_session_factory()() as session:
            rows = (await session.execute(text(sql), params)).mappings()
        return [Suggestion(phrase=row["phrase"], trending=row["trending"],
                           score=round(row["score"], 4)) for row in rows]

    async def record(self, phrase: str, receipt: UUID, matched: bool) -> None:
        # Independent transaction after the response. Never store arbitrary input.
        async with get_session_factory()() as session, session.begin():
            await session.execute(text("""
                delete from inkfig_internal.search_receipts where receipt in (
                  select receipt from inkfig_internal.search_receipts
                  where expires_at <= now() order by expires_at limit 100
                )
            """))
            if not matched:
                await session.execute(text("""
                    update inkfig_internal.search_suggestions set empty_streak=least(3,empty_streak+1)
                    where is_active and normalized_phrase=:phrase
                """), {"phrase": phrase})
                return
            await session.execute(text("""
                with changed as (
                  update inkfig_internal.search_suggestions set
                    empty_streak=0, search_count=search_count+1,
                    recent_weight=1 + recent_weight * exp(-greatest(0,extract(epoch from now()-last_searched_at))/604800),
                    last_searched_at=now()
                  where id=(
                    select id from inkfig_internal.search_suggestions
                    where is_active and normalized_phrase=:phrase
                    order by tag_key nulls last,id limit 1
                  ) returning id
                )
                insert into inkfig_internal.search_receipts(receipt,suggestion_id)
                select :receipt,id from changed
            """), {"phrase": phrase, "receipt": receipt})

    async def engage(self, receipt: UUID) -> None:
        async with get_session_factory()() as session, session.begin():
            await session.execute(text("""
            with consumed as (
              delete from inkfig_internal.search_receipts
              where receipt=:receipt and expires_at > now() returning suggestion_id
            )
            update inkfig_internal.search_suggestions set successful_search_count=successful_search_count+1
            where id in (select suggestion_id from consumed)
            """), {"receipt": receipt})
