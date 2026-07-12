from googleapiclient.discovery import build


def get_gmail_service(token):

    service = build(
        "gmail",
        "v1",
        credentials=token
    )

    return service