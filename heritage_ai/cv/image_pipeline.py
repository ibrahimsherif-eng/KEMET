import io
import warnings

from PIL import (
    Image,
    ImageOps,
    JpegImagePlugin,
    PngImagePlugin,
    UnidentifiedImageError,
    WebPImagePlugin,
)


def decode_image(data: bytes, max_pixels: int) -> Image.Image:
    # Use only registered upload formats, bypassing YOLO's global Image.open HEIF installer.
    if data.startswith(b"\xff\xd8\xff"):
        decoder = JpegImagePlugin.JpegImageFile
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        decoder = PngImagePlugin.PngImageFile
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        decoder = WebPImagePlugin.WebPImageFile
    else:
        raise ValueError("Use a valid JPEG, PNG, or WebP image.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with decoder(io.BytesIO(data)) as probe:
                if probe.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ValueError("Use a JPEG, PNG, or WebP image.")
                if probe.width * probe.height > max_pixels:
                    raise ValueError("Image dimensions are too large.")
                probe.verify()
            with decoder(io.BytesIO(data)) as decoded:
                return ImageOps.exif_transpose(decoded).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError("The image is invalid or exceeds the image safety limit.") from error


def inspect_features(image: Image.Image, size: int = 640) -> dict:
    """Educational descriptors; actual learned feature extraction happens inside YOLO.

    Production YOLO performs stride-aware letterboxing, RGB CHW conversion and /255.
    This preview does not replace that preprocessing or alter detection coordinates.
    """
    import numpy as np

    preview = ImageOps.pad(image, (size, size), color=(114, 114, 114))
    normalized = np.asarray(preview, dtype=np.float32) / 255.0
    return {"rgb": preview, "normalized": normalized,
            "channel_mean": normalized.mean(axis=(0, 1)).tolist(),
            "grayscale": ImageOps.grayscale(preview)}
