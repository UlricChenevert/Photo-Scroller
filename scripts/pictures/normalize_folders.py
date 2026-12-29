from scripts.pictures.folder_paths import is_inside


def normalize_folders(folders):
    """Tidy the paths, and drop repeats and folders that another one already includes."""
    paths = dict.fromkeys("/" + "/".join(p for p in f.split("/") if p) for f in folders)
    return tuple(
        path
        for path in paths
        if not any(other != path and is_inside(path, other) for other in paths)
    )
