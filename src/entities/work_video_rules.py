VIDEO_EXTENSIONS = {"video/mp4": ".mp4", "video/webm": ".webm"}
MAX_VIDEO_BYTES = 6 * 1024 * 1024
MAX_VIDEO_POSTER_BYTES = 512 * 1024
MIN_VIDEO_SECONDS = 1
MAX_VIDEO_SECONDS = 20
VIDEO_SEARCH_MIN_SIMILARITY = 0.20
R2_VIDEO_PREFIX = "r2-video/"
R2_PUBLISHED_BUCKET = "inkfig-video-published"
R2_STAGING_BUCKET = "inkfig-video-staging"


def is_video_path(path: str) -> bool:
    return path.endswith((".mp4", ".webm"))


def poster_path(path: str) -> str:
    return f"{path}.poster.jpg"
