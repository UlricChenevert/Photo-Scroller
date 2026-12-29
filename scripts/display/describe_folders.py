from scripts.pictures.folder_paths import split_path

LONGEST = 22


def describe_folders(folders):
    """Short text for the folder button."""
    if len(folders) > 1:
        return f"{len(folders)} folders"
    name = split_path(folders[0])[1] or "All files"
    return name if len(name) <= LONGEST else name[: LONGEST - 1] + "…"
