from app.ai.ocr.extract_text import (
    extract_text_from_image,
    extract_text_from_pdf
)

# IMAGE TEST
image_path = "sample.jpg"

text = extract_text_from_image(image_path)

print("\nEXTRACTED TEXT:\n")
print(text)