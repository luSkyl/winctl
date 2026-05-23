from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .paths import runs_dir
from .screen import screenshot


@dataclass(frozen=True)
class OCRBox:
    text: str
    confidence: float | None
    left: int
    top: int
    width: int
    height: int

    @property
    def center(self) -> tuple[int, int]:
        return self.left + self.width // 2, self.top + self.height // 2

    def as_dict(self) -> dict[str, object]:
        x, y = self.center
        return {
            "text": self.text,
            "confidence": self.confidence,
            "rect": {
                "left": self.left,
                "top": self.top,
                "width": self.width,
                "height": self.height,
                "right": self.left + self.width,
                "bottom": self.top + self.height,
            },
            "center": {"x": x, "y": y},
        }


class OCRError(RuntimeError):
    pass


def _load_image(path: Path):
    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - dependency dependent
        raise OCRError("OCR requires Pillow. Install with: python -m pip install -e .[ocr]") from exc
    return Image.open(path)


def _pytesseract_ocr(image_path: Path) -> list[OCRBox]:
    if shutil.which("tesseract") is None:
        raise OCRError(
            "OCR requires the Tesseract executable on PATH. Install Tesseract OCR, "
            "then run: python -m pip install -e .[ocr]"
        )
    try:
        import pytesseract
        from pytesseract import Output
    except Exception as exc:  # pragma: no cover - dependency dependent
        raise OCRError("OCR requires pytesseract. Install with: python -m pip install -e .[ocr]") from exc

    image = _load_image(image_path)
    data = pytesseract.image_to_data(image, output_type=Output.DICT)
    boxes: list[OCRBox] = []
    count = len(data.get("text", []))
    for index in range(count):
        text = str(data["text"][index]).strip()
        if not text:
            continue
        raw_conf = data.get("conf", [None] * count)[index]
        try:
            confidence = float(raw_conf)
            if confidence < 0:
                confidence = None
        except (TypeError, ValueError):
            confidence = None
        boxes.append(
            OCRBox(
                text=text,
                confidence=confidence,
                left=int(data["left"][index]),
                top=int(data["top"][index]),
                width=int(data["width"][index]),
                height=int(data["height"][index]),
            )
        )
    return boxes


def recognize(image_path: Path | None = None) -> dict[str, object]:
    path = image_path or runs_dir() / "ocr-source.bmp"
    if image_path is None:
        screenshot(path)
    boxes = _pytesseract_ocr(path)
    return {"image_path": str(path), "items": [box.as_dict() for box in boxes]}


def find_text(text: str, image_path: Path | None = None, case_sensitive: bool = False) -> dict[str, object]:
    data = recognize(image_path)
    needle = text if case_sensitive else text.casefold()
    matches = []
    for item in data["items"]:
        haystack = str(item["text"])
        compare = haystack if case_sensitive else haystack.casefold()
        if needle in compare:
            matches.append(item)
    return {"image_path": data["image_path"], "query": text, "matches": matches}
