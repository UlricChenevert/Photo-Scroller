from scripts.nextcloud.remote_file import RemoteFile
from scripts.pictures.filter_pictures import filter_pictures


def test_keeps_only_supported_extensions_ignoring_case():
    files = [RemoteFile(n) for n in ("a.jpg", "B.JPG", "notes.txt", "c.png", "jpg", "d.jpg.zip")]
    kept = filter_pictures(files, (".jpg", ".png"))
    assert [f.name for f in kept] == ["a.jpg", "B.JPG", "c.png"]


def test_empty_listing():
    assert filter_pictures([], (".jpg",)) == []
