from datetime import datetime, timezone

import pytest

from scripts.errors import NextcloudError
from scripts.nextcloud.parse_listing import parse_listing

LISTING = """<?xml version="1.0"?>
<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
 <d:response>
  <d:href>/remote.php/dav/files/sam/Photos/</d:href>
  <d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop>
   <d:status>HTTP/1.1 200 OK</d:status></d:propstat>
 </d:response>
 <d:response>
  <d:href>/remote.php/dav/files/sam/Photos/Sub.jpg/</d:href>
  <d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop>
   <d:status>HTTP/1.1 200 OK</d:status></d:propstat>
 </d:response>
 <d:response>
  <d:href>/remote.php/dav/files/sam/Photos/50%25%20%231%20%C3%A9t%C3%A9.jpg</d:href>
  <d:propstat><d:prop><d:resourcetype/>
   <d:getlastmodified>Tue, 06 Jan 2026 10:00:00 GMT</d:getlastmodified></d:prop>
   <d:status>HTTP/1.1 200 OK</d:status></d:propstat>
 </d:response>
 <d:response>
  <d:href>/remote.php/dav/files/sam/Photos/undated.png</d:href>
  <d:propstat><d:prop><d:resourcetype/></d:prop>
   <d:status>HTTP/1.1 200 OK</d:status></d:propstat>
  <d:propstat><d:prop><d:getlastmodified/></d:prop>
   <d:status>HTTP/1.1 404 Not Found</d:status></d:propstat>
 </d:response>
 <d:response>
  <d:href>/remote.php/dav/files/sam/Photos/bad-date.png</d:href>
  <d:propstat><d:prop><d:resourcetype/>
   <d:getlastmodified>yesterday</d:getlastmodified></d:prop>
   <d:status>HTTP/1.1 200 OK</d:status></d:propstat>
 </d:response>
</d:multistatus>""".encode()


def test_returns_files_with_decoded_names_and_skips_folders():
    names = [f.name for f in parse_listing(LISTING)]
    assert names == ["50% #1 été.jpg", "undated.png", "bad-date.png"]


def test_reads_modified_date_and_tolerates_missing_or_bad_ones():
    first, undated, bad = parse_listing(LISTING)
    assert first.modified == datetime(2026, 1, 6, 10, tzinfo=timezone.utc)
    assert undated.modified is None
    assert bad.modified is None


def test_empty_folder():
    assert parse_listing(b'<d:multistatus xmlns:d="DAV:"/>') == []


@pytest.mark.parametrize("body", [b"", b"<html><body>Login<br></body>", b"<html/>"])
def test_answer_that_is_not_a_listing(body):
    with pytest.raises(NextcloudError, match="server_url"):
        parse_listing(body)
