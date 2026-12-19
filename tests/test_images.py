import io

import pytest
from PIL import Image

from heritage_ai.cv.image_pipeline import decode_image


@pytest.mark.parametrize("mean,contrast,expected", [
    (70, 38, False), (69, 38, True), (70, 37, True),
])
def test_display_enhancement_boundaries(mean, contrast, expected):
    import numpy as np

    from heritage_ai.cv.analysis import _display_copy

    original = np.full((16, 16, 3), 64, dtype=np.uint8)
    preview, operations = _display_copy(original, mean, contrast)
    assert bool(operations) is expected
    assert not np.shares_memory(original, preview)
    assert (original == 64).all()


def test_dimensions_are_bounded_before_decode():
    data = io.BytesIO()
    Image.new("RGB", (100, 100)).save(data, format="PNG")
    with pytest.raises(ValueError, match="dimensions"):
        decode_image(data.getvalue(), 100)


def test_orientation_is_applied_and_metadata_is_not_needed():
    data = io.BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (10, 20)).save(data, format="JPEG", exif=exif)
    decoded = decode_image(data.getvalue(), 1000)
    assert decoded.size == (20, 10)
    assert decoded.mode == "RGB"


def test_other_formats_are_rejected():
    data = io.BytesIO()
    Image.new("RGB", (10, 10)).save(data, format="GIF")
    with pytest.raises(ValueError, match="JPEG"):
        decode_image(data.getvalue(), 1000)


def test_upload_decoder_is_independent_of_yolo_pillow_patch(monkeypatch):
    def unexpected_open(*args, **kwargs):
        raise AssertionError("Must not invoke automatic format plugin installation")
    monkeypatch.setattr(Image, 'open', unexpected_open)
    data = io.BytesIO()
    Image.new('RGB', (8, 8)).save(data, format='PNG')
    assert decode_image(data.getvalue(), 1000).size == (8, 8)
    with pytest.raises(ValueError):
        decode_image(b'not an image', 1000)


def test_normalized_features_are_bounded():
    from heritage_ai.cv.image_pipeline import inspect_features
    result = inspect_features(Image.new('RGB', (20, 10), 'red'), 32)
    assert result['normalized'].shape == (32, 32, 3)
    assert 0 <= result['normalized'].min() <= result['normalized'].max() <= 1
