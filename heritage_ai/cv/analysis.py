"""Inspectable, deterministic image characteristics. No material or inscription claims."""
import io

import cv2
import numpy as np
from PIL import Image, ImageOps


def _display_copy(rgb: np.ndarray, mean: float, contrast: float) -> tuple[np.ndarray, list[str]]:
    """Enhance only the preview when either raw grayscale measure is low."""
    if mean >= 70 and contrast >= 38:
        return rgb.copy(), []
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    lab[:, :, 0] = clahe.apply(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), ["adaptive_contrast"]


def describe(image: Image.Image) -> tuple[dict, Image.Image]:
    """Measure the unmodified working image and return a separate display preview."""
    rgb = np.asarray(ImageOps.contain(image, (640, 640)), dtype=np.uint8)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    mean = float(gray.mean())
    contrast = float(gray.std())
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    enhanced, operations = _display_copy(rgb, mean, contrast)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    saturation = float(hsv[:, :, 1].mean())
    edges = cv2.Canny(gray, 80, 160)
    colors = np.asarray(Image.fromarray(rgb).resize((64, 64))).reshape(-1, 3)
    bins = np.floor(colors / 64).astype(np.int16)
    counts = np.bincount(bins[:, 0] * 16 + bins[:, 1] * 4 + bins[:, 2], minlength=64)
    dominant = np.argsort(counts)[-3:][::-1]
    palette = [[int((v // 16) * 64 + 32), int(((v // 4) % 4) * 64 + 32),
                int((v % 4) * 64 + 32)] for v in dominant]
    info = {"width": image.width, "height": image.height, "brightness": round(mean / 255, 3),
            "contrast": round(contrast / 128, 3), "sharpness": round(sharpness, 1),
            "saturation": round(saturation / 255, 3),
            "edge_density": round(float(np.count_nonzero(edges)) / edges.size, 3),
            "dominant_rgb": palette, "operations": operations,
            "limitations": ["Colors do not establish material.",
                            "Edges do not establish shape, date, identity or inscriptions."]}
    return info, Image.fromarray(enhanced)


def thumbnail(image: Image.Image) -> str:
    import base64

    output = io.BytesIO()
    ImageOps.contain(image, (360, 360)).save(output, format="JPEG", quality=76)
    return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def annotated(image: Image.Image, predictions: list[dict]) -> Image.Image:
    from PIL import ImageDraw

    output = image.copy()
    draw = ImageDraw.Draw(output)
    for item in predictions:
        x1, y1, x2, y2 = item["box"]
        draw.rectangle((x1 * output.width, y1 * output.height,
                        x2 * output.width, y2 * output.height), outline="#13e2ca", width=4)
    return output
