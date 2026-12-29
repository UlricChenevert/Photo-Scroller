def join_path(folder, name):
    return f"{folder.rstrip('/')}/{name}"


def split_path(path):
    """Return the folder and the name of a file or folder."""
    folder, _, name = path.rpartition("/")
    return folder or "/", name


def is_inside(folder, parent):
    """Whether folder is the parent itself or anywhere below it."""
    return folder == parent or folder.startswith(join_path(parent, ""))
