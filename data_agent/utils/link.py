import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

from common.constants import DEFAULT_LINK_LIFETIME_SECONDS, EXPIRED_LINK_LABEL

_LINK_ID = r"link-[0-9a-f]{10}"

# A link ID is either the target of a markdown link or stands on its own. The guards around the second
# form keep an ID-shaped piece of a longer name, such as a file name, from being taken for a link ID.
_LINK_PATTERN = re.compile(
    rf"\[(?P<label>[^\]\n]*)\]\(\s*<?(?P<target>{_LINK_ID})>?\s*\)"
    rf"|(?<![\w/.-])(?P<bare>{_LINK_ID})(?![\w-])"
)

_SIGNED_AT_PARAM = "x-amz-date"
_LIFETIME_PARAM = "x-amz-expires"
_SIGNED_AT_FORMAT = "%Y%m%dT%H%M%SZ"


def find_link_ids(text: str) -> set[str]:
    return {match.group("target") or match.group("bare") for match in _LINK_PATTERN.finditer(text)}


def resolve_link_ids(text: str, link_map: dict[str, str]) -> str:
    def replace(match: re.Match) -> str:
        link_id = match.group("target") or match.group("bare")
        url = link_map.get(link_id)
        if url:
            return match.group(0).replace(link_id, url)

        # A link ID without a live URL must not stay a link: the browser would open it as a page of the chat.
        if match.group("target") is None:
            return f"({EXPIRED_LINK_LABEL})"

        return f"{match.group('label')} ({EXPIRED_LINK_LABEL})".strip()

    return _LINK_PATTERN.sub(replace, text)


def get_link_expiry(url: str) -> datetime:
    # A presigned URL carries the time it was signed at and the number of seconds it stays valid.
    params = {key.lower(): values[-1] for key, values in parse_qs(urlsplit(url).query).items()}
    try:
        signed_at = datetime.strptime(params[_SIGNED_AT_PARAM], _SIGNED_AT_FORMAT).replace(tzinfo=timezone.utc)
        return signed_at + timedelta(seconds=int(params[_LIFETIME_PARAM]))
    except (KeyError, ValueError):
        return datetime.now(timezone.utc) + timedelta(seconds=DEFAULT_LINK_LIFETIME_SECONDS)
