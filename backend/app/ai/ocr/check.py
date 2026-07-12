from paddleocr import PaddleOCR

ocr = PaddleOCR(
    lang='en',
    use_gpu=False
)

print("OCR READY")