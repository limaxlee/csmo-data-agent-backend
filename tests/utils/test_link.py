from datetime import datetime, timedelta, timezone

from common.constants import DEFAULT_LINK_LIFETIME_SECONDS
from data_agent.utils import find_link_ids, resolve_link_ids, get_link_expiry

_LINK_ID = "link-e0a0bd739f"
_OTHER_LINK_ID = "link-de5ccf5a33"
_URL = "https://storage.example/bucket/Metal-B%20Inspector/a.jpg?X-Amz-Date=20261207T093933Z&X-Amz-Expires=7200"


class TestLinkUtils:
    def test_find_link_ids(self):
        assert find_link_ids("No links here") == set()
        assert find_link_ids(f"[View Data]({_LINK_ID})") == {_LINK_ID}
        assert find_link_ids(f"[View Data](<{_LINK_ID}>) and {_OTHER_LINK_ID}.") == {_LINK_ID, _OTHER_LINK_ID}
        assert find_link_ids(f"| 1 | [View Data]({_LINK_ID}) |\n| 2 | [View Data]({_LINK_ID}) |") == {_LINK_ID}

        # Too short, not hex, or a piece of a longer name: not a link ID.
        for text in [
            "link-e0a0bd739", "link-e0a0bd739g", "LINK-E0A0BD739F", f"up{_LINK_ID}.jpg", f"{_LINK_ID}0",
            f"data/{_LINK_ID}", f"{_LINK_ID}-copy", f"https://storage.example/{_LINK_ID}"
        ]:
            assert find_link_ids(text) == set()

    def test_resolve_link_ids(self):
        link_map = {_LINK_ID: _URL}

        assert resolve_link_ids("No links here", link_map) == "No links here"
        assert resolve_link_ids(f"[View Data]({_LINK_ID})", link_map) == f"[View Data]({_URL})"
        assert resolve_link_ids(f"[View Data](<{_LINK_ID}>)", link_map) == f"[View Data](<{_URL}>)"
        assert resolve_link_ids(f"Download: {_LINK_ID}.", link_map) == f"Download: {_URL}."

        # A link ID without a live URL turns into plain text.
        assert resolve_link_ids(f"[View Data]({_OTHER_LINK_ID})", link_map) == "View Data (link expired)"
        assert resolve_link_ids(f"[View Data]( <{_OTHER_LINK_ID}> )", link_map) == "View Data (link expired)"
        assert resolve_link_ids(f"[]({_OTHER_LINK_ID})", link_map) == "(link expired)"
        assert resolve_link_ids(f"Download: {_OTHER_LINK_ID}.", link_map) == "Download: (link expired)."
        assert resolve_link_ids(f"[View Data]({_LINK_ID})", {}) == "View Data (link expired)"

        table = (
            f"| 1 | a.jpg | [View Data]({_LINK_ID}) |\n"
            f"| 2 | b.jpg | [View Data]({_OTHER_LINK_ID}) |"
        )
        assert resolve_link_ids(table, link_map) == (
            f"| 1 | a.jpg | [View Data]({_URL}) |\n"
            f"| 2 | b.jpg | View Data (link expired) |"
        )

        # Ordinary links, and names that only look like a link ID, are left alone.
        untouched = f"[Docs](https://storage.example/{_LINK_ID}) and up{_OTHER_LINK_ID}.jpg"
        assert resolve_link_ids(untouched, link_map) == untouched

        # A URL that was put in is not read again, even if it holds something ID-shaped.
        nested_url = f"https://storage.example/a.jpg?name= {_OTHER_LINK_ID}"
        assert resolve_link_ids(f"[View Data]({_LINK_ID})", {_LINK_ID: nested_url}) == f"[View Data]({nested_url})"

    def test_get_link_expiry(self):
        assert get_link_expiry(_URL) == datetime(2026, 12, 7, 11, 39, 33, tzinfo=timezone.utc)
        assert get_link_expiry(
            "https://storage.example/a.zip?x-amz-date=20261207T230000Z&x-amz-expires=3600"
        ) == datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc)

        # An address that does not say when it expires gets the default lifetime, counted from now.
        for url in [
            "https://storage.example/a.jpg",
            "https://storage.example/a.jpg?X-Amz-Date=20261207T093933Z",
            "https://storage.example/a.jpg?X-Amz-Date=yesterday&X-Amz-Expires=7200",
            "https://storage.example/a.jpg?X-Amz-Date=20261207T093933Z&X-Amz-Expires=soon",
            "not a url",
            ""
        ]:
            before = datetime.now(timezone.utc)
            expiry = get_link_expiry(url)
            after = datetime.now(timezone.utc)

            lifetime = timedelta(seconds=DEFAULT_LINK_LIFETIME_SECONDS)
            assert before + lifetime <= expiry <= after + lifetime
