import pytest
from PIL import Image

from scripts.display.load_image import load_image
from scripts.errors import ImageError


def save(tmp_path, data, name="p.img"):
    path = tmp_path / name
    path.write_bytes(data)
    return path


def test_picture_keeps_its_full_size(tmp_path, make_image_bytes):
    path = save(tmp_path, make_image_bytes(size=(4000, 200)))
    assert load_image(path).size == (4000, 200)


@pytest.mark.parametrize("image_format", ["JPEG", "HEIF"])
def test_camera_rotation_is_applied_once(tmp_path, make_image_bytes, image_format):
    exif = Image.Exif()
    exif[0x0112] = 6  # stored sideways
    path = save(tmp_path, make_image_bytes(size=(64, 32), image_format=image_format, exif=exif))
    assert load_image(path).size == (32, 64)


@pytest.mark.parametrize("image_format", ["PNG", "JPEG", "GIF", "BMP", "WEBP", "HEIF"])
def test_supported_formats(tmp_path, make_image_bytes, image_format):
    path = save(tmp_path, make_image_bytes(size=(64, 32), image_format=image_format))
    image = load_image(path)
    assert (image.size, image.mode) == ((64, 32), "RGB")
    red, green, blue = image.getpixel((32, 16))
    assert red > 200 and green < 60 and blue < 60


def test_file_is_released_after_loading(tmp_path, make_image_bytes):
    path = save(tmp_path, make_image_bytes())
    load_image(path)
    path.unlink()


@pytest.mark.parametrize("image_format", ["JPEG", "HEIF"])
def test_corrupt_or_cut_off_picture(tmp_path, make_image_bytes, image_format):
    whole = make_image_bytes(size=(300, 300), image_format=image_format)
    for data in (b"", b"not an image", whole[: len(whole) // 2]):
        with pytest.raises(ImageError, match="broken.img"):
            load_image(save(tmp_path, data, "broken.img"))
