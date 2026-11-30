"""CLI bridge used by the loopback video review fixture."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import asyncpg  # type: ignore[import-untyped]

from src.app.services.video_tag_scoring import TagPrototype, score_video_tags, unit_vector
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.voyage_embeddings import VoyageMultimodalEmbeddingClient


async def read_catalog(settings: Settings) -> list[TagPrototype]:
    connection = await asyncpg.connect(
        settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1),
        timeout=5,
        command_timeout=5,
    )
    try:
        async with connection.transaction(readonly=True):
            rows = await connection.fetch("""
                select t.key, t.name_en, t.name_ar, e.embedding::text as embedding
                from public.tag_embeddings e join public.tags t on t.key = e.tag_key
                where e.model_name = $1 and t.visual_prompt is not null
            """, settings.voyage_model)
        if not rows:
            raise RuntimeError("The configured catalog has no Voyage tag prototypes.")
        return [
            TagPrototype(row["key"], row["name_en"], row["name_ar"], json.loads(row["embedding"]))
            for row in rows
        ]
    finally:
        await connection.close()


def prepare_video(source: Path, max_bytes: int) -> bytes:
    if not 0 < source.stat().st_size <= max_bytes:
        raise ValueError("The review video exceeds its size limit.")
    with TemporaryDirectory(prefix="inkfig-voyage-") as directory:
        output = Path(directory) / "voyage.mp4"
        subprocess.run([
            os.environ.get("INKFIG_REVIEW_FFMPEG", "ffmpeg"),
            "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-i", str(source),
            "-map", "0:v:0", "-an", "-sn", "-dn", "-t", "20",
            "-filter_threads", "1",
            "-vf", "fps=2,scale=640:640:force_original_aspect_ratio=decrease,pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output),
        ], check=True, timeout=30, capture_output=True)
        if not 0 < output.stat().st_size <= max_bytes:
            raise ValueError("The prepared Voyage video exceeds its size limit.")
        return output.read_bytes()


async def run(settings: Settings, video: Path | None, query: str | None) -> dict[str, object]:
    model = VoyageMultimodalEmbeddingClient(
        settings.voyage_api_key,
        settings.voyage_secret_id,
        settings.voyage_model,
        settings.voyage_embedding_dimension,
    )
    if query is not None:
        return {"embedding": unit_vector(await model.embed_query(query))}
    if video is None:
        raise ValueError("A video file is required.")
    catalog = await read_catalog(settings)
    vector = await model.embed_video(prepare_video(video, model.max_video_bytes))
    return {
        "model": model.model_name,
        "embedding": unit_vector(vector),
        "tags": [asdict(tag) for tag in score_video_tags(vector, catalog)],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--video", type=Path)
    action.add_argument("--query", type=str)
    options = parser.parse_args()
    try:
        settings = Settings(_env_file=options.env_file)  # type: ignore[call-arg]
        print(json.dumps(asyncio.run(run(settings, options.video, options.query))))
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        print(f"Video review indexing failed: {type(error).__name__}{f' HTTP {status}' if status else ''}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
