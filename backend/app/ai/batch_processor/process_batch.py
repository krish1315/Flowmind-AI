import os

from app.ai.pipeline.flowmind_pipeline import (
    analyze_image,
    analyze_pdf
)

from app.ai.file_detector.detect_file_type import (
    detect_file_type
)


# =========================
# PROCESS BATCH
# =========================

def process_batch(folder_path):

    results = []


    files = os.listdir(folder_path)


    for file_name in files:

        file_path = os.path.join(
            folder_path,
            file_name
        )


        # =========================
        # DETECT FILE TYPE
        # =========================

        file_info = detect_file_type(
            file_path
        )


        category = file_info["category"]


        # =========================
        # IMAGE PIPELINE
        # =========================

        if category == "image":

            result = analyze_image(
                file_path
            )


        # =========================
        # PDF PIPELINE
        # =========================

        elif category == "pdf":

            result = analyze_pdf(
                file_path
            )


        # =========================
        # UNSUPPORTED
        # =========================

        else:

            result = {
                "error": "Unsupported file type"
            }


        results.append({

            "file_name": file_name,

            "file_type": category,

            "result": result
        })


    return results