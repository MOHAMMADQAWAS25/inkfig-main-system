from io import BytesIO

import av
import pytest
from PIL import Image

from src.infrastructure.integrations.exhibition_watermark import (
    exhibition_watermark,
    render_exhibition_image,
    render_exhibition_video,
)


def test_exhibition_watermark_preserves_original_colors_and_has_no_backplate() -> None:
    logo = Image.new("RGBA", (3, 2), (97, 125, 43, 255))
    banner = Image.new("RGB", (4, 2), (144, 35, 41))
    overlay, (left, top) = exhibition_watermark((800, 400), logo, banner)

    assert left == 10
    assert top + overlay.height == 390
    mid = overlay.height // 2
    assert overlay.getpixel((0, mid)) == (97, 125, 43, 209)
    assert overlay.getpixel((overlay.width - 1, mid)) == (144, 35, 41, 255)
    assert overlay.getpixel((60, mid)) == (0, 0, 0, 0)


def test_portrait_banner_keeps_both_ends_and_original_proportions() -> None:
    logo = Image.new("RGBA", (3, 2), "red")
    banner = Image.new("RGB", (40, 80), "white")
    banner.paste("green", (0, 0, 40, 10))
    banner.paste("blue", (0, 70, 40, 80))

    overlay, (left, top) = exhibition_watermark((800, 400), logo, banner)
    banner_size = (24, 48)
    complete = overlay.crop((overlay.width - banner_size[0], 0, overlay.width, overlay.height))
    assert complete.size == banner_size
    assert complete.getbbox() == (0, 0, *banner_size)
    assert complete.getpixel((12, 1)) == (0, 128, 0, 255)
    assert complete.getpixel((12, 46)) == (0, 0, 255, 255)
    assert (left, top + overlay.height) == (10, 390)


def test_exhibition_watermark_fits_a_single_pixel_frame() -> None:
    logo = Image.new("RGBA", (100, 1), "red")
    overlay, position = exhibition_watermark((1, 1), logo, logo)

    assert overlay.size == (1, 1)
    assert position == (0, 0)


def test_render_exhibition_image_keeps_original_pixels_and_dimensions() -> None:
    source = Image.new("RGB", (400, 300), "white")
    logo = Image.new("RGBA", (3, 2), "red")

    with Image.open(BytesIO(render_exhibition_image(source, logo, None))) as rendered:
        assert rendered.format == "WEBP"
        assert rendered.size == source.size
        red, green, blue = rendered.convert("RGB").getpixel((15, 275))
        assert red > 220 and green < 120 and blue < 120
    assert source.getpixel((15, 275)) == (255, 255, 255)



@pytest.mark.parametrize(("container", "codec", "audio_codec"), [
    ("mp4", "libx264", "aac"),
    ("webm", "libvpx", "libopus"),
])
def test_video_watermark_keeps_frames_and_audio(
    container: str, codec: str, audio_codec: str
) -> None:
    original = BytesIO()
    with av.open(original, mode="w", format=container) as output:
        video = output.add_stream(codec, rate=4)
        assert isinstance(video, av.VideoStream)
        video.width, video.height, video.pix_fmt = 320, 240, "yuv420p"
        audio = output.add_stream(audio_codec, rate=48000)
        assert isinstance(audio, av.AudioStream)
        audio.layout = "mono"
        for index in range(4):
            frame = av.VideoFrame.from_image(Image.new("RGB", (320, 240), "white"))
            frame.pts = index
            output.mux(video.encode(frame))
            sample = av.AudioFrame(format="s16", layout="mono", samples=12000)
            sample.sample_rate = 48000
            sample.pts = index * 12000
            for plane in sample.planes:
                plane.update(bytes(plane.buffer_size))
            output.mux(audio.encode(sample))
        output.mux(video.encode())
        output.mux(audio.encode())

    logo = Image.new("RGBA", (3, 2), "red")
    marked = render_exhibition_video(original.getvalue(), f"video/{container}", logo, None)
    with av.open(BytesIO(marked), mode="r") as result:
        frames = list(result.decode(video=0))
        assert len(frames) == 4
        assert [frame.time for frame in frames] == pytest.approx(
            [frames[0].time + index / 4 for index in range(4)]
        )
        for frame in frames:
            red, green, blue = frame.to_image().getpixel((15, 220))
            assert red > 220 and green < 120 and blue < 120
    with av.open(BytesIO(marked), mode="r") as result:
        assert sum(frame.samples for frame in result.decode(audio=0)) >= 47000


def test_animated_artwork_keeps_all_frames() -> None:
    first = Image.new("RGB", (96, 72), "white")
    second = Image.new("RGB", (96, 72), "black")
    original = BytesIO()
    first.save(original, "GIF", save_all=True, append_images=[second], duration=[100, 200], loop=0)
    logo = Image.new("RGBA", (3, 2), "red")
    with Image.open(original) as source:
        result = render_exhibition_image(source, logo, None)
    with Image.open(BytesIO(result)) as marked:
        assert marked.n_frames == 2
        assert marked.info["loop"] == 0
        for index, duration in enumerate((100, 200)):
            marked.seek(index)
            marked.load()
            assert marked.info["duration"] == duration
