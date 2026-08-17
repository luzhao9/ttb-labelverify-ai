\
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image, ImageOps


def _resize_for_ocr(image: np.ndarray) -> np.ndarray:
    """Resize to a practical OCR range while limiting unnecessary latency."""
    height, width = image.shape[:2]
    longest = max(height, width)

    if longest < 1200:
        scale = 1200 / longest
    elif longest > 2200:
        scale = 2200 / longest
    else:
        return image

    return cv2.resize(
        image,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA,
    )


def preprocess_image(pil_image: Image.Image) -> np.ndarray:
    """
    Prepare a label image for OCR.

    The prototype intentionally uses lightweight, deterministic processing
    to keep latency low and avoid outbound API dependencies.
    """
    image = ImageOps.exif_transpose(pil_image).convert("RGB")
    rgb = np.array(image)
    rgb = _resize_for_ocr(rgb)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    # Contrast-limited adaptive histogram equalization helps with uneven lighting.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    # Mild denoising preserves character edges better than aggressive smoothing.
    gray = cv2.bilateralFilter(gray, 5, 40, 40)

    # Adaptive threshold is useful for photos with shadows/glare.
    processed = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    return processed
