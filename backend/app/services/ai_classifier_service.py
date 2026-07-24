def classify_document(subject, filename, snippet):

    text = f"""
    {subject}
    {filename}
    {snippet}
    """.lower()

    # IMPORTANT EMAILS

    important_keywords = [

        "invoice",
        "payment",
        "deadline",
        "assignment",
        "exam",
        "meeting",
        "zoom",
        "interview",
        "offer letter",
        "resume shortlisted",
        "verification",
        "otp",
        "security alert",
        "account activation",
        "transaction",
        "receipt"
    ]


    # UNWANTED EMAILS

    unwanted_keywords = [

        "unsubscribe",
        "sale",
        "discount",
        "offer",
        "reward",
        "cashback",
        "promotion",
        "marketing",
        "newsletter",
        "sponsored",
        "register now",
        "limited time",
        "buy now",
        "hackathon",
        "webinar",
        "linkedin",
        "celebrated this",
        "liked this",
        "connections in common",
        "internshala",
        "unstop",
        "amazon rewards",
        "swag",
        "free course"
    ]


    # DOCUMENT TYPES

    if filename.endswith(".pptx"):
        return "ppt"

    if filename.endswith(".xlsx"):
        return "excel"

    if filename.endswith(".pdf"):
        if "invoice" in text:
            return "invoice"


    # IMPORTANT CHECK

    for word in important_keywords:

        if word in text:
            return "important"


    # UNWANTED CHECK

    for word in unwanted_keywords:

        if word in text:
            return "unwanted"


    return "unknown"