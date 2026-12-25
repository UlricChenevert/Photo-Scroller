def filter_pictures(files, extensions):
    """Keep the files whose name ends in one of the (lower-case) extensions."""
    return [file for file in files if file.name.lower().endswith(tuple(extensions))]
