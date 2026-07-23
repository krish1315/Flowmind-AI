from app.ai.file_detector.detect_file_type import (
    detect_file_type
)


files = [
    "assignment.pdf",
    "slides.pptx",
    "invoice.xlsx",
    "image.jpg",
    "notes.docx"
]


for file in files:

    result = detect_file_type(file)

    print(result)