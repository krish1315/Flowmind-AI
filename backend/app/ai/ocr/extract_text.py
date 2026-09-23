import os
import tempfile

os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"

import paddle
from paddle.base.libpaddle import AnalysisConfig

if not hasattr(AnalysisConfig, 'set_optimization_level'):
    def _set_optimization_level(self, level):
        return None
    AnalysisConfig.set_optimization_level = _set_optimization_level

from paddleocr import PaddleOCR
from pdf2image import convert_from_path, convert_from_bytes
from PIL import Image


_ocr_instance = None


def _get_ocr():
    global _ocr_instance
    if _ocr_instance is None:
        _ocr_instance = PaddleOCR(
            use_angle_cls=True,
            lang="en"
        )
    return _ocr_instance


def extract_text_from_image(image_path):

    ocr = _get_ocr()
    result = ocr.ocr(image_path)

    extracted_text = ""

    for line in result[0]:

        text = line[1][0]

        extracted_text += text + " "

    return extracted_text.strip()


def extract_text_from_pdf(pdf_path):

    pages = convert_from_path(pdf_path)

    full_text = ""

    for i, page in enumerate(pages):

        temp_image = f"temp_page_{i}.jpg"

        page.save(temp_image, "JPEG")

        text = extract_text_from_image(temp_image)

        full_text += text + "\n"

        os.remove(temp_image)

    return full_text


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract text from PDF given as raw bytes (avoids writing a real temp PDF
    to disk for OCR processing used during email sync). Falls back to empty
    string on error so the surrounding pipeline never breaks."""
    if not pdf_bytes:
        return ""
    try:
        pages = convert_from_bytes(pdf_bytes)
    except Exception as exc:  # noqa: BLE001
        print(f"[ocr] pdf2image conversion failed: {exc}")
        return ""
    full_text_parts = []
    temp_image_paths = []
    try:
        for i, page in enumerate(pages):
            with tempfile.NamedTemporaryFile(prefix=f"ocr_page_{i}_", suffix=".jpg", delete=False) as f:
                temp_image = f.name
            page.save(temp_image, "JPEG")
            temp_image_paths.append(temp_image)
            try:
                page_text = extract_text_from_image(temp_image)
                if page_text:
                    full_text_parts.append(page_text)
            except Exception as exc:  # noqa: BLE001
                print(f"[ocr] page {i} OCR failed: {exc}")
    finally:
        for p in temp_image_paths:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:  # noqa: BLE001
                pass
    return "\n".join(full_text_parts).strip()
