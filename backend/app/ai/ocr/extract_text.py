import os

os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"
from paddleocr import PaddleOCR
from pdf2image import convert_from_path
from PIL import Image
import os


# LOAD OCR MODEL
ocr = PaddleOCR(
    use_angle_cls=True,
    lang="en"
)


def extract_text_from_image(image_path):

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