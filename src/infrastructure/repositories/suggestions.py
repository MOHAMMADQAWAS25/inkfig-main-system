import hmac
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.repositories.suggestions import ManagedSuggestion, SearchSignal, Suggestion, SuggestionAction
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
        preference = "coalesce((select least(1.0,coalesce(max(p.points),0)/6) from preferences p where p.tag_key=any(evidence.tags)),0)"
    sql = f"""
      with {preference_cte}
      candidates as (
        select s.id, s.phrase, s.normalized_phrase, s.group_key,
               stats.trend,
               0.35 * ({quality})
               + 0.25 * least(1.0, ln(1+stats.searches)/ln(101))
               + 0.15 * ({preference})
               + 0.10 * (stats.engaged::float / (stats.searches+3))
               + 0.05 * least(1.0, evidence.total / 20.0) as base
        from inkfig_internal.search_suggestions s
        left join inkfig_internal.search_candidates c on c.phrase_key=s.normalized_phrase
        cross join lateral (
            select sum(g.search_count) searches,sum(g.successful_search_count) engaged,
                   sum(g.recent_weight * exp(-greatest(0,extract(epoch from now()-g.last_searched_at))/604800)) trend
            from inkfig_internal.search_suggestions g
            where g.work_id is null and g.is_active and g.group_key=s.group_key
        ) stats
        cross join lateral (
            select count(distinct w.work_id) as total, array_agg(distinct tags.tag_key) as tags
            from (
                select unnest(c.work_ids) as work_id where (select enabled from inkfig_internal.search_policy)
                union
                select wt.work_id from public.work_tags wt
                where wt.tag_key=coalesce(s.tag_key,c.seed_tag)
            ) source
            join inkfig_internal.visible_works w on w.work_id=source.work_id
            join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
            join public.work_embeddings e on e.work_id=w.work_id
            join public.work_types t on t.type_id=w.type_id
            left join public.work_tags tags on tags.work_id=w.work_id
            where w.status='published' {scope}
        ) evidence
        where s.work_id is null and s.is_active and s.empty_streak < 3
          and not exists (select 1 from inkfig_internal.search_candidates hidden
                          where hidden.group_key=s.group_key and hidden.state in ('hidden','blocked'))
          and {match} and length(s.phrase) between 3 and 60 and evidence.total > 0
          and (c.state is null or c.state in ('active','curated'))
          and (s.candidate_key is null or (select enabled from inkfig_internal.search_policy))
          and (c.artist_only is not true or exists (
              select 1 from public.user_profiles profile
              join public.user_accounts artist using(user_id)
              join inkfig_internal.visible_works art on art.owner_user_id=artist.user_id
              where artist.account_status='active' and art.status='published'
                and inkfig_internal.search_key(profile.full_name)=c.phrase_key
          ))
      ), ranked as (
        select distinct on (group_key) phrase, trend >= 3 as trending,
               base + 0.10 * least(1.0,trend/10) as score
        from candidates order by group_key,score desc,id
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

    async def record(self, signal: SearchSignal) -> None:
        async with get_session_factory()() as db, db.begin():
            await self.record_in(db, signal)

    @staticmethod
    async def record_in(db: AsyncSession, signal: SearchSignal) -> None:
        params = signal.model_dump()
        await db.execute(text("set local statement_timeout='1400ms'"))
        policy = (await db.execute(text("""
            select p.required_users,p.daily_limit from inkfig_internal.search_policy p
            join public.user_accounts a on a.user_id=:viewer
            where p.enabled and a.is_active and a.account_status='active'
              and a.email_verified_at is not null
              and a.created_at <= now()-make_interval(hours=>p.min_age_hours)
        """), params)).first()
        if not policy:
            return
        group = await _lock_group(db, signal.key)
        params["group"] = group
        # The first approved spelling represents the group, including for admin controls.
        # Resolve before checking repeat limits and never store unvalidated aliases.
        representative = (await db.execute(text("""
            select phrase_key,phrase,state from inkfig_internal.search_candidates
            where group_key=:group order by (state in ('blocked','hidden')) desc,
                (state='curated') desc, updated_at,phrase_key limit 1
        """), params)).first()
        existing = representative.state if representative else None
        if existing in ('blocked','hidden'):
            return
        if representative:
            params.update(key=representative.phrase_key, phrase=representative.phrase)
        else:
            tag_row = (await db.execute(text("""
                select normalized_phrase, phrase from inkfig_internal.search_suggestions
                where work_id is null and tag_key is not null and is_active and group_key=:group
                order by id limit 1
            """), params)).first()
            if tag_row:
                params.update(key=tag_row.normalized_phrase, phrase=tag_row.phrase)

        def blinded(kind: str) -> bytes:
            return hmac.digest(signal.group_secret, f"{kind}:{group}".encode(), "sha256")

        if not signal.works:
            params["empty"] = blinded("empty")
            await db.execute(text("""
                with fresh as (
                  insert into inkfig_internal.search_limits as l(digest,expires_at)
                  select :empty,now()+interval '24 hours' where exists (
                    select 1 from inkfig_internal.search_suggestions
                    where work_id is null and is_active and group_key=:group and empty_streak<3)
                  on conflict(digest) do update set expires_at=excluded.expires_at
                  where l.expires_at<=now() returning 1
                )
                update inkfig_internal.search_suggestions set empty_streak=least(3,empty_streak+1)
                where work_id is null and is_active and group_key=:group and exists(select 1 from fresh)
            """), params)
            return
        params.update(voter=blinded("vote"), replay=blinded("repeat"))
        works = (await db.execute(text("""
            select array_agg(distinct w.work_id) from inkfig_internal.visible_works w
            join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
            join public.work_embeddings e on e.work_id=w.work_id
            where w.status='published' and w.work_id=any(cast(:works as uuid[]))
        """), params)).scalar()
        if not works:
            return
        params["works"] = works
        tag = await db.scalar(text("""
            select id from inkfig_internal.search_suggestions where tag_key is not null
            and is_active and normalized_phrase=:key order by id limit 1
        """), params)
        if tag is None and existing not in ('active','curated'):
            if not await _qualify(db, params, policy.required_users, policy.daily_limit):
                return
        if tag is not None:
            await db.execute(text("""
                insert into inkfig_internal.search_candidates(phrase_key,phrase,state,work_ids)
                values(:key,:phrase,'active',:works)
                on conflict(phrase_key) do update set work_ids=excluded.work_ids,updated_at=now()
            """), params)
        else:
            await db.execute(text("""
                update inkfig_internal.search_candidates set work_ids=:works,updated_at=now()
                where phrase_key=:key
            """), params)
        # Even repeat searches can restore relevance, but cannot inflate popularity.
        await db.execute(text("""
            update inkfig_internal.search_suggestions set empty_streak=0
            where work_id is null and group_key=:group and empty_streak>0
        """), params)
        fresh = await db.scalar(text("""
            insert into inkfig_internal.search_limits as l(digest,expires_at)
            values(:replay,now()+interval '30 days')
            on conflict(digest) do update set expires_at=excluded.expires_at
            where l.expires_at<=now() returning 1
        """), params)
        if not fresh:
            return
        await db.execute(text("""
            with changed as (
              update inkfig_internal.search_suggestions set
                search_count=search_count+1,
                recent_weight=1 + recent_weight * exp(-greatest(0,extract(epoch from now()-last_searched_at))/604800),
                last_searched_at=now()
              where id=(select id from inkfig_internal.search_suggestions
                        where is_active and work_id is null and normalized_phrase=:key
                        order by tag_key nulls last,id limit 1) returning id
            )
            insert into inkfig_internal.search_receipts(receipt,suggestion_id)
            select :receipt,id from changed
        """), params)

    async def catalog(self) -> list[ManagedSuggestion]:
        async with get_session_factory()() as db:
            rows = (await db.execute(text(CATALOG))).mappings()
            return [ManagedSuggestion.model_validate(dict(row)) for row in rows]

    async def manage(self, action: SuggestionAction, key: str) -> bool:
        async with get_session_factory()() as db, db.begin():
            return await manage_in(db, action, key)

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


async def _qualify(db: AsyncSession, params: dict[str, object], required: int, cap: int) -> bool:
    params.update(cap=cap, artist_only=False)
    if params["vocabulary"]:
        # Unknown tokens may only form an exact name of an artist with published work.
        unknown = await db.scalar(text("""
            select exists (
              select unnest(cast(:vocabulary as text[]))
              except
              select regexp_split_to_table(normalized_phrase,' ')
              from inkfig_internal.search_suggestions where tag_key is not null and is_active
            )
        """), params)
        if unknown:
            if not await db.scalar(text("""
                select 1 from public.user_profiles p join public.user_accounts a using(user_id)
                join inkfig_internal.visible_works w on w.owner_user_id=a.user_id
                where a.account_status='active' and w.status='published'
                  and inkfig_internal.search_key(p.full_name)=:key limit 1
            """), params):
                return False
            params["artist_only"] = True
    if await db.scalar(text("""
        select 1 from inkfig_internal.search_votes
        where phrase_key=:key and voter=:voter and expires_at>now()
    """), params):
        return False
    if not await db.scalar(text("""
        insert into inkfig_internal.search_limits as l(digest,expires_at)
        values(:quota,now()+interval '24 hours')
        on conflict(digest) do update set
            hits=case when l.expires_at<=now() then 1 else l.hits+1 end,
            expires_at=case when l.expires_at<=now() then excluded.expires_at else l.expires_at end
        where l.expires_at<=now() or l.hits<:cap returning 1
    """), params):
        return False
    await db.execute(text("""
        insert into inkfig_internal.search_candidates(phrase_key,phrase,state,work_ids,artist_only)
        values(:key,:phrase,'pending',:works,:artist_only)
        on conflict(phrase_key) do update set updated_at=now(),work_ids=excluded.work_ids,
            artist_only=excluded.artist_only
    """), params)
    if required > 1:
        await db.execute(text("""
            insert into inkfig_internal.search_votes(phrase_key,voter) values(:key,:voter)
            on conflict(phrase_key,voter) do update set expires_at=excluded.expires_at
        """), params)
        count = await db.scalar(text("""
            select count(*) from inkfig_internal.search_votes where phrase_key=:key and expires_at>now()
        """), params)
        if int(count or 0) < required:
            return False
    await db.execute(text("""
        update inkfig_internal.search_candidates set state='active' where phrase_key=:key
    """), params)
    await _publish(db,params)
    return True


async def _publish(db: AsyncSession, params: dict[str, object]) -> None:
    await db.execute(text("delete from inkfig_internal.search_votes where phrase_key=:key"), params)
    await db.execute(text("""
        insert into inkfig_internal.search_suggestions(candidate_key,phrase,language)
        select phrase_key,phrase,case when phrase ~ '[ء-ي]' then 'ar' else 'en' end
        from inkfig_internal.search_candidates where phrase_key=:key
          and not exists(select 1 from inkfig_internal.search_suggestions
                         where normalized_phrase=:key and tag_key is not null)
        on conflict(candidate_key) do update set empty_streak=0
    """), params)


CATALOG = """
    select coalesce(c.phrase,min(s.phrase)) phrase,
           case when c.state in ('hidden','blocked','pending') then c.state
                when min(s.empty_streak)>=3 then 'retired'
                else coalesce(c.state,'tag') end state,
           coalesce(sum(s.search_count),0) searches,coalesce(sum(s.successful_search_count),0) engagements,
           min(s.tag_key) tag_key
    from inkfig_internal.search_candidates c full join
      (select * from inkfig_internal.search_suggestions where work_id is null) s
      on s.normalized_phrase=c.phrase_key
    group by coalesce(c.phrase_key,s.normalized_phrase),c.phrase,c.state,c.updated_at
    order by c.updated_at desc nulls last,searches desc,phrase
"""


async def _lock_group(db: AsyncSession, key: str) -> str:
    group = str(await db.scalar(text("select inkfig_internal.search_group(:key)"), {"key":key}))
    await db.execute(text("select pg_advisory_xact_lock(hashtextextended(:group,6141))"), {"group":group})
    return group


async def manage_in(db: AsyncSession, action: SuggestionAction, key: str) -> bool:
    params: dict[str, object] = dict(key=key,phrase=action.phrase.strip(),tag=action.tag_key)
    params["group"] = await _lock_group(db, key)
    if action.action == "seed":
        if await db.scalar(text("""
            select 1 from inkfig_internal.search_candidates where group_key=:group and state='blocked'
        """), params):
            return False
        if not await db.scalar(text("select 1 from public.tags where key=:tag"), params):
            return False
    elif action.action != "block" and not await db.scalar(text("""
        select 1 from inkfig_internal.search_candidates where phrase_key=:key
        union all select 1 from inkfig_internal.search_suggestions
        where tag_key is not null and normalized_phrase=:key
    """), params):
        return False
    if action.action == "approve":
        # Removing a preemptive block cannot publish a phrase without evidence.
        released = await db.scalar(text("""
            delete from inkfig_internal.search_candidates c
            where c.phrase_key=:key and c.state='blocked' and c.seed_tag is null
              and cardinality(c.work_ids)=0 and not exists (
                select 1 from inkfig_internal.search_suggestions where normalized_phrase=:key and tag_key is not null
              ) returning 1
        """), params)
        if released:
            return True
    params["state"] = {"hide":"hidden","block":"blocked","approve":"curated","seed":"curated"}[action.action]
    await db.execute(text("""
        insert into inkfig_internal.search_candidates as c(phrase_key,phrase,state,seed_tag)
        values(:key,:phrase,:state,:tag)
        on conflict(phrase_key) do update set state=excluded.state,updated_at=now(),
        seed_tag=coalesce(excluded.seed_tag,c.seed_tag)
    """), params)
    await db.execute(text("delete from inkfig_internal.search_votes where phrase_key=:key"), params)
    if action.action in ("approve","seed"):
        await _publish(db,params)
        await db.execute(text("""
            update inkfig_internal.search_suggestions set empty_streak=0
            where group_key=:group and work_id is null
        """), params)
    return True


async def expire_search_data() -> None:
    async with get_session_factory()() as db, db.begin():
        for table in ("search_votes", "search_limits", "search_receipts"):
            await db.execute(text(f"delete from inkfig_internal.{table} where expires_at<=now()"))
        await db.execute(text("""
            delete from inkfig_internal.search_candidates
            where state='pending' and updated_at<=now()-interval '30 days'
        """))
