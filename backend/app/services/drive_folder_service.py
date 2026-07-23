def get_or_create_folder(
    drive_service,
    folder_name,
    parent_id=None
):

    query = (
        f"name='{folder_name}' "
        f"and mimeType='application/vnd.google-apps.folder' "
        f"and trashed=false"
    )

    if parent_id:
        query += f" and '{parent_id}' in parents"

    response = drive_service.files().list(
        q=query,
        fields="files(id, name)"
    ).execute()

    folders = response.get("files", [])

    # USE EXISTING FOLDER
    if folders:
        return folders[0]["id"]

    # CREATE NEW FOLDER
    metadata = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder"
    }

    if parent_id:
        metadata["parents"] = [parent_id]

    folder = drive_service.files().create(
        body=metadata,
        fields="id"
    ).execute()

    return folder["id"]