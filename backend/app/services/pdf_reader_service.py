from PyPDF2 import PdfReader
import io


def extract_pdf_text(file_data):

    pdf_stream = io.BytesIO(file_data)

    reader = PdfReader(pdf_stream)

    text = ""

    for page in reader.pages:

        text += page.extract_text() or ""

    return text