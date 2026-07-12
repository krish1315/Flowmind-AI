from googleapiclient.discovery import build


def get_drive_service(credentials):

    service = build(
        "drive",
        "v3",
        credentials=credentials
    )

    return service