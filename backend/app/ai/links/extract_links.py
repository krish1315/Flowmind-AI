import re


# =========================
# REGEX URL EXTRACTION
# =========================

URL_PATTERN = r'(https?://[^\s]+)'


# =========================
# LINK CLASSIFIER
# =========================

def classify_link(url):

    url = url.lower()

    if "forms.gle" in url or "docs.google.com/forms" in url:
        return "Google Form"

    elif "meet.google.com" in url:
        return "Google Meet"

    elif "zoom.us" in url:
        return "Zoom"

    elif "drive.google.com" in url:
        return "Google Drive"

    elif "classroom.google.com" in url:
        return "Google Classroom"

    elif "moodle" in url:
        return "Moodle"

    elif "teams.microsoft.com" in url:
        return "Microsoft Teams"

    elif "razorpay" in url:
        return "Payment Link"

    elif "paypal" in url:
        return "Payment Link"

    else:
        return "Unknown"


# =========================
# MAIN LINK EXTRACTION
# =========================

def extract_links(text):

    urls = re.findall(URL_PATTERN, text)

    results = []

    for url in urls:

        results.append({
            "url": url,
            "type": classify_link(url)
        })

    return results