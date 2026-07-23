import mimetypes
import os


# =========================
# FILE TYPE DETECTOR
# =========================

def detect_file_type(file_path):

    mime_type, _ = mimetypes.guess_type(file_path)

    extension = os.path.splitext(file_path)[1].lower()


    # =========================
    # IMAGE FILES
    # =========================

    if extension in [
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".webp"
    ]:

        return {
            "category": "image",
            "extension": extension,
            "mime_type": mime_type
        }


    # =========================
    # PDF
    # =========================

    elif extension == ".pdf":

        return {
            "category": "pdf",
            "extension": extension,
            "mime_type": mime_type
        }


    # =========================
    # PPT
    # =========================

    elif extension in [
        ".ppt",
        ".pptx"
    ]:

        return {
            "category": "ppt",
            "extension": extension,
            "mime_type": mime_type
        }


    # =========================
    # EXCEL
    # =========================

    elif extension in [
        ".xls",
        ".xlsx",
        ".csv"
    ]:

        return {
            "category": "excel",
            "extension": extension,
            "mime_type": mime_type
        }


    # =========================
    # DOCX
    # =========================

    elif extension in [
        ".doc",
        ".docx"
    ]:

        return {
            "category": "document",
            "extension": extension,
            "mime_type": mime_type
        }


    # =========================
    # UNKNOWN
    # =========================

    return {
        "category": "unknown",
        "extension": extension,
        "mime_type": mime_type
    }