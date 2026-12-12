from contextlib import closing
import re
import sqlite3

import pytest

from src.entities.work_video_rules import VIDEO_SEARCH_MIN_SIMILARITY
from src.infrastructure.repositories.work_repository import SEARCH_PAGE_SQL


def test_video_search_requires_both_scores_and_pages_combined_results() -> None:
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript("""
            attach database ':memory:' as inkfig_internal;
            attach database ':memory:' as public;
            create table inkfig_internal.visible_works (
                work_id integer, created_at integer, mime_type text,
                status text, type_id integer, owner_user_id integer
            );
            create table work_embeddings (work_id integer, model_name text, embedding real);
            create table work_types (type_id integer, code text);
            create table user_accounts (user_id integer, account_status text);
            create table public.work_video_frame_embeddings (
                work_id integer, model_name text, embedding real
            );
            insert into work_types values (1, 'video'), (2, 'digital-art');
            insert into user_accounts values (1, 'active'), (2, 'active'), (3, 'inactive');
        """)
        # Test the production ranking SQL with fixture similarity scores as the inputs.
        database.executemany(
            "insert into inkfig_internal.visible_works values (?, 1, ?, 'published', ?, ?)",
            [
                (1, "video/mp4", 1, 1), (2, "video/webm", 1, 1),
                (3, "video/mp4", 1, 1), (4, "image/png", 2, 1),
                (5, "image/png", 2, 1), (6, "video/mp4", 1, 1),
                (7, "video/mp4", 1, 2), (8, "video/mp4", 1, 3),
                (9, "video/mp4", 1, 1),
            ],
        )
        database.executemany(
            "insert into work_embeddings values (?, 'current', ?)",
            [
                (1, .25), (2, .19), (3, .98), (4, .5625), (5, .29),
                (6, .45), (7, .375), (8, .99), (9, .20), (10, .99),
            ],
        )
        database.executemany(
            "insert into public.work_video_frame_embeddings values (?, 'current', ?)",
            [
                (1, .40), (1, .875), (2, .99), (3, .19), (4, .99), (7, .75),
                (8, .99), (9, .20), (10, .99),
            ],
        )
        database.execute("insert into public.work_video_frame_embeddings values (1, 'old', .99)")
        page_sql = re.sub(
            r"1 - \(\s*(e|frame)\.embedding operator\(extensions\.<=>\) "
            r"cast\(:embedding as extensions\.vector\)\s*\)",
            r"\1.embedding",
            SEARCH_PAGE_SQL,
        )
        params = {
            "min_similarity": .30, "video_min_similarity": VIDEO_SEARCH_MIN_SIMILARITY,
            "limit": 10, "offset": 0,
        }
        base_filter = "w.status = 'published'"
        result_query = "select work_id, similarity_score from page order by similarity_score desc, work_id desc"
        rows = database.execute(page_sql.format(filters=base_filter) + result_query, params).fetchall()
        assert [work_id for work_id, _ in rows] == [7, 4, 1, 6, 9]
        assert [score for _, score in rows] == pytest.approx([.5625, .5625, .5625, .45, .20])

        type_and_artist_filter = base_filter + " and t.code = 'video' and w.owner_user_id = 1"
        page = database.execute(
            page_sql.format(filters=type_and_artist_filter) + result_query,
            dict(params, limit=1, offset=1),
        ).fetchall()
        assert page == [(6, .45)]
