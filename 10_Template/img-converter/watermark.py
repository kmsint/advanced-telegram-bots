import io
import warnings

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = 'font.otf'
# The text takes up to this share of the photo's width
TEXT_WIDTH_SHARE = 0.8
MAX_SIDE = 10_000


def put_watermark(photo: bytes, text: str, font_path: str = FONT_PATH) -> bytes:
    """Draws the text in the middle of the photo and returns a JPEG."""
    # A small file can describe a huge image. Pillow warns about images over ~89 megapixels
    # and refuses those over ~179 while opening, before the MAX_SIDE check below runs;
    # both become ValueError, which app.py reports to the user instead of retrying
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        try:
            image = Image.open(io.BytesIO(photo))
        except (Image.DecompressionBombWarning, Image.DecompressionBombError) as error:
            raise ValueError(f'Photo is too large: {error}') from error
    if max(image.size) > MAX_SIDE:
        raise ValueError(f'Photo is too large: {image.size}')
    image = image.convert('RGB')
    width, height = image.size

    # Binary search for the largest font size whose text still fits TEXT_WIDTH_SHARE of the width
    low, high = 1, height
    while low < high:
        size = (low + high + 1) // 2
        left, _, right, _ = ImageFont.truetype(font_path, size=size).getbbox(text)
        if right - left <= width * TEXT_WIDTH_SHARE:
            low = size
        else:
            high = size - 1
    font = ImageFont.truetype(font_path, size=low)

    ImageDraw.Draw(image).text(
        (width / 2, height / 2), text, font=font, fill=(240, 10, 10), anchor='mm', align='center',
    )
    result = io.BytesIO()
    image.save(result, format='JPEG', quality=90)
    return result.getvalue()
