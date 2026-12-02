from io import BytesIO

import av
import pytest
from PIL import Image

from src.infrastructure.integrations.exhibition_watermark import (
    exhibition_watermark,
    render_exhibition_image,
    render_exhibition_video,
)


def test_exhibition_watermark_preserves_logo_colors_and_uses_white_text() -> None:
    logo = Image.new("RGBA", (3, 2), (97, 125, 43, 255))
    overlay, (left, top) = exhibition_watermark((800, 400), logo, "Exhibition 2026")

    assert (left, top + overlay.height) == (10, 390)
    mid = overlay.height // 2
    assert overlay.getpixel((0, mid)) == (97, 125, 43, 158)
    assert overlay.getpixel((47, mid)) == (0, 0, 0, 0)
    assert overlay.getpixel((53, mid)) == (255, 255, 255, 158)
    name = overlay.crop((62, 0, overlay.width, overlay.height))
    assert name.getchannel("A").getbbox() is not None
    assert name.getchannel("A").getextrema() == (0, 158)


def test_arabic_name_is_rendered_inside_narrow_artwork() -> None:
    logo = Image.new("RGBA", (3, 2), "red")
    size = (200, 400)
    overlay, (left, top) = exhibition_watermark(size, logo, "\u0645\u0639\u0631\u0636 2026")
    assert left + overlay.width < size[0] and top + overlay.height < size[1]
    assert overlay.crop((31, 0, overlay.width, overlay.height)).getbbox() is not None


def test_exhibition_watermark_fits_a_single_pixel_frame() -> None:
    logo = Image.new("RGBA", (100, 1), "red")
    overlay, position = exhibition_watermark((1, 1), logo, "Exhibition")

    assert overlay.size == (1, 1)
    assert position == (0, 0)


def test_render_exhibition_image_keeps_original_pixels_and_dimensions() -> None:
    source = Image.new("RGB", (400, 300), "white")
    logo = Image.new("RGBA", (3, 2), "red")

    with Image.open(BytesIO(render_exhibition_image(source, logo, "Exhibition 2026"))) as rendered:
        assert rendered.format == "WEBP"
        assert rendered.size == source.size
        red, green, blue = rendered.convert("RGB").getpixel((15, 275))
        assert red > 210 and green < 155 and blue < 155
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
    marked = render_exhibition_video(original.getvalue(), f"video/{container}", logo, "Exhibition 2026")
    with av.open(BytesIO(marked), mode="r") as result:
        frames = list(result.decode(video=0))
        assert len(frames) == 4
        assert [frame.time for frame in frames] == pytest.approx(
            [frames[0].time + index / 4 for index in range(4)]
        )
        for frame in frames:
            red, green, blue = frame.to_image().getpixel((15, 220))
            assert red > 210 and green < 155 and blue < 155
    with av.open(BytesIO(marked), mode="r") as result:
        assert sum(frame.samples for frame in result.decode(audio=0)) >= 47000


def test_animated_artwork_keeps_all_frames() -> None:
    first = Image.new("RGB", (96, 72), "white")
    second = Image.new("RGB", (96, 72), "black")
    original = BytesIO()
    first.save(original, "GIF", save_all=True, append_images=[second], duration=[100, 200], loop=0)
    logo = Image.new("RGBA", (3, 2), "red")
    with Image.open(original) as source:
        result = render_exhibition_image(source, logo, "Exhibition 2026")
    with Image.open(BytesIO(result)) as marked:
        assert marked.n_frames == 2
        assert marked.info["loop"] == 0
        for index, duration in enumerate((100, 200)):
            marked.seek(index)
            marked.load()
            assert marked.info["duration"] == duration
