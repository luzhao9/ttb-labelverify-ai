\
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pytesseract
from pytesseract import Output


@dataclass
class OCRResult:
    text: str
    confidence: float


def run_ocr(image: np.ndarray) -> OCRResult:
    """
    Run local Tesseract OCR once for speed.

    Tesseract 4+ uses an LSTM-based OCR engine. Keeping OCR local avoids
    runtime dependence on external ML endpoints and reduces privacy/network risk.
    """
    config = "--oem 3 --psm 6 -c preserve_interword_spaces=1"
    data = pytesseract.image_to_data(image, output_type=Output.DICT, config=config)

    words: list[str] = []
    confidences: list[float] = []

    n = len(data.get("text", []))
    last_block = last_par = last_line = None

    for i in range(n):
        raw = (data["text"][i] or "").strip()
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1.0

        if not raw:
            continue

        block = data["block_num"][i]
        par = data["par_num"][i]
        line = data["line_num"][i]

        if words and (block, par, line) != (last_block, last_par, last_line):
            words.append("\n")

        words.append(raw)
        if conf >= 0:
            confidences.append(conf)

        last_block, last_par, last_line = block, par, line

    # Clean spacing around line breaks while preserving text order.
    text = " ".join(words).replace(" \n ", "\n").replace("\n ", "\n").strip()
    confidence = sum(confidences) / len(confidences) if confidences else 0.0
    return OCRResult(text=text, confidence=confidence)
