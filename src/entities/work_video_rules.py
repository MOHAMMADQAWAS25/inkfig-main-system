VIDEO_EXTENSIONS = {"video/mp4": ".mp4", "video/webm": ".webm"}
MAX_VIDEO_BYTES = 6 * 1024 * 1024
MAX_VIDEO_SECONDS = 20


def is_video_path(path: str) -> bool:
    return path.endswith((".mp4", ".webm"))


def poster_path(path: str) -> str:
    return f"{path}.poster.jpg"
