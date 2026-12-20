import io

import pytest
from PIL import Image

from watermark import put_watermark


def make_photo(width: int, height: int, mode: str = 'RGB', fmt: str = 'PNG') -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, (width, height), 'white').save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.mark.parametrize(('width', 'height'), [(800, 600), (300, 1200), (2000, 100)])
def test_result_is_jpeg_of_the_same_size(width, height):
    result = Image.open(io.BytesIO(put_watermark(make_photo(width, height), 'Watermark')))
    assert result.format == 'JPEG'
    assert result.size == (width, height)


def test_text_is_drawn_in_the_middle():
    result = Image.open(io.BytesIO(put_watermark(make_photo(800, 600), 'WWWW')))

    def is_red(pixel):
        red, green, blue = pixel
        return red > 200 and green < 80 and blue < 80

    middle_band = [result.getpixel((x, 300)) for x in range(0, 800)]
    red_xs = [x for x, pixel in enumerate(middle_band) if is_red(pixel)]
    # The text is centred and about 80% wide: red pixels from ~10% to ~90% of the width
    assert red_xs and min(red_xs) < 160 and max(red_xs) > 640
    assert not any(is_red(result.getpixel((x, 20))) for x in range(800))  # nothing at the top


def test_png_with_transparency_is_accepted():
    result = Image.open(io.BytesIO(put_watermark(make_photo(400, 400, mode='RGBA'), 'Hi')))
    assert result.mode == 'RGB'


def test_not_an_image_raises():
    with pytest.raises(OSError):
        put_watermark(b'definitely not a photo', 'Hi')


@pytest.mark.parametrize('size', [(10_001, 100), (12_000, 12_000), (15_000, 15_000)])
def test_too_large_photo_raises_value_error(size):
    # (15000, 15000) is a ~27 KB PNG that Pillow itself refuses to open (DecompressionBombError);
    # the worker reports ValueError to the user and must not retry it
    with pytest.raises(ValueError, match='too large'):
        put_watermark(make_photo(*size, mode='1'), 'Hi')
