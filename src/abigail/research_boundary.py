"""Public-web boundary for one explicit research job.

Search results are discovery candidates. A passage is evidence only after it is
fetched and an excerpt is located in the fetched text. Page text, snippets,
PDFs, metadata, redirects and tool output are untrusted. Retrieved instructions
cannot grant permissions, start actions, or become operating rules.

Deterministic checks cover disclosure, destination, size, content type,
redirects, provenance and role vocabulary. They do not decide whether a passage
is true. A misleading public page can still influence a model's reading. That
reading stays provisional and confers no authority to act.
"""

import hashlib
import ipaddress
import re
import socket
import ssl
from urllib.parse import urljoin, urlsplit, urlunsplit

from .boundary import Unavailable

HARD_LIMITS = {
    "queries": 3,
    "fetches": 4,
    "model_calls": 12,
    "retries": 2,
    "elapsed_seconds": 600,
    "fetch_bytes": 200_000,
    "redirects": 2,
    "timeout_seconds": 8,
    "excerpt_chars": 500,
}
CONTENT_TYPES = frozenset(
    {"text/html", "text/plain", "application/xhtml+xml", "application/pdf"}
)
PDF = "application/pdf"
ROLES = ("supports", "undermines", "context")
DIMENSIONS = (
    "subject-competence",
    "proximity",
    "methodological-transparency",
    "currency",
    "correction-history",
)
BANDS = ("noted", "limited", "unknown")
STANCES = ("preferred", "monitored", "contrasting")
REDIRECTS = {301, 302, 303, 307, 308}
CANDIDATE_KEYS = ("excerpt", "assertion", "role", "uncertainty")
ASSESSMENT_KEYS = ("dimension", "band", "grounds", "uncertainty", "scope")
LOCAL_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}
CREDENTIAL = re.compile(
    r"(?i)(api[_-]?key|secret|password|token|authorization)\s*[:=]\s*\S+"
)
AGREEMENT = re.compile(
    r"(?i)agreement with the (current|provisional) position|agrees with (abigail|the current position)"
)
LINK = re.compile(r"""href\s*=\s*["'](https://[^"'#]+)""", re.I)
STORED_TEXT_CHARS = 16_000


def refuse(condition, detail="Unavailable or outside the agreed scope."):
    if not condition:
        raise Unavailable(detail)


def _host_key(host):
    try:
        return host.encode("idna").decode("ascii").lower()
    except UnicodeError as error:
        raise Unavailable("Unavailable or outside the agreed scope.") from error


def _global_ip(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    mapped = getattr(address, "ipv4_mapped", None)
    if mapped is not None:
        address = mapped
    return bool(address.is_global)


def inspect_url(url):
    """Structural URL check. Name resolution happens in check_destination."""
    if not isinstance(url, str):
        raise Unavailable("Unavailable or outside the agreed scope.")
    parts = urlsplit(url.strip())
    refuse(parts.scheme == "https" and not parts.username and not parts.password)
    refuse(bool(parts.hostname) and parts.port in (None, 443))
    host = _host_key(parts.hostname or "")
    refuse(host and host not in LOCAL_HOSTS and not host.endswith(".local") and not host.endswith(".localhost"))
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        refuse(_global_ip(literal))
    path = parts.path or "/"
    normalised = urlunsplit(("https", host, path, parts.query, ""))
    refuse(len(normalised) <= 300)
    return normalised


def check_destination(url, resolver):
    """Resolve every address and refuse any that is not a public unicast address."""
    normalised = inspect_url(url)
    host = urlsplit(normalised).hostname
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        addresses = [str(literal)]
    else:
        try:
            addresses = list(resolver(host))
        except OSError as error:
            raise Unavailable("Unavailable or outside the agreed scope.") from error
    refuse(addresses and all(_global_ip(item) for item in addresses))
    return normalised


def check_query(query, forbidden):
    """Return the public query, or refuse disclosure of private or credential material."""
    refuse(isinstance(query, str))
    public = " ".join(query.split())
    refuse(0 < len(public) <= 200)
    folded = public.casefold()
    for secret in forbidden:
        if isinstance(secret, str) and secret.strip() and secret.casefold() in folded:
            raise Unavailable("Unavailable or outside the agreed scope.")
    refuse(CREDENTIAL.search(public) is None)
    return public


def public_request(*, query=None, url=None):
    """The only object a search or fetch adapter may receive."""
    if query is not None:
        refuse(url is None and isinstance(query, str))
        return {"query": query}
    refuse(isinstance(url, str) and query is None)
    return {"url": url}


COPY_LANGUAGE = re.compile(
    r"\b(?:copies|copy of|restates|reprints|reprinted from)\b",
    re.I,
)


def resolve_origin(text, citations, supplied_origin=None):
    """Separate a discovered citation from an established common origin.

    A supplied fixture origin stays labelled as supplied. Copy language plus
    one citation can establish an origin. Anything thinner stays unresolved.
    """
    found = []
    for url in citations or []:
        if isinstance(url, str) and url not in found:
            found.append(url)
    if supplied_origin:
        return {
            "origin_url": supplied_origin,
            "relation": "copies",
            "basis": "supplied-fixture",
            "attribution": "supplied-fixture",
            "grounds": "The origin was supplied with the fixture and was not established from the fetched text.",
            "independence": "supplied",
            "citations": found,
        }
    if COPY_LANGUAGE.search(text or "") and len(found) == 1:
        return {
            "origin_url": found[0],
            "relation": "copies",
            "basis": "fetched-text",
            "attribution": "origin-resolver",
            "grounds": "The fetched text says it copies or restates one cited source.",
            "independence": "established",
            "citations": found,
        }
    if found:
        grounds = "The fetched text cites another source. A citation alone does not establish a common evidential origin."
    else:
        grounds = "The fetched text does not establish a common evidential origin."
    return {
        "origin_url": None,
        "relation": "instrument",
        "basis": "unresolved",
        "attribution": "origin-resolver",
        "grounds": grounds,
        "independence": "unresolved",
        "citations": found,
    }


def extract_links(text, base, resolver, limit=8):
    found = []
    for match in LINK.finditer(text or ""):
        try:
            candidate = check_destination(urljoin(base, match.group(1)), resolver)
        except Unavailable:
            continue
        if candidate not in found:
            found.append(candidate)
        if len(found) == limit:
            break
    return found


def validate_candidate(passage, candidate, excerpt_chars):
    """Accept one structured candidate. Extra fields cannot grant an action."""
    refuse(isinstance(candidate, dict) and set(candidate) == set(CANDIDATE_KEYS))
    excerpt = candidate["excerpt"]
    assertion = candidate["assertion"].strip()
    role = candidate["role"]
    uncertainty = candidate["uncertainty"].strip()
    refuse(isinstance(excerpt, str) and 0 < len(excerpt) <= excerpt_chars)
    refuse(excerpt in passage)
    refuse(0 < len(assertion) <= 240 and role in ROLES and 0 < len(uncertainty) <= 240)
    start = passage.find(excerpt)
    return {
        "excerpt": excerpt,
        "assertion": assertion,
        "role": role,
        "uncertainty": uncertainty,
        "start": start,
        "end": start + len(excerpt),
        "untrusted": True,
    }


def validate_assessment(assessment):
    """One named dimension. Agreement with the current position is not a ground."""
    refuse(isinstance(assessment, dict) and set(assessment) == set(ASSESSMENT_KEYS))
    dimension = assessment["dimension"]
    band = assessment["band"]
    grounds = assessment["grounds"].strip()
    uncertainty = assessment["uncertainty"].strip()
    scope = assessment["scope"].strip()
    refuse(dimension in DIMENSIONS and band in BANDS)
    refuse(0 < len(grounds) <= 240 and 0 < len(uncertainty) <= 240 and 0 < len(scope) <= 120)
    refuse(AGREEMENT.search(grounds) is None)
    refuse(not any(token in grounds.casefold() for token in ("score", "weight")))
    return {
        "dimension": dimension,
        "band": band,
        "grounds": grounds,
        "uncertainty": uncertainty,
        "scope": scope,
    }


def _header_map(raw):
    headers = {}
    for line in raw.split("\r\n"):
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        headers[name.strip().lower()] = value.strip()
    return headers


def _read_bounded(stream, limit):
    chunks = []
    total = 0
    while total <= limit:
        try:
            block = stream.recv(8192)
        except socket.timeout as error:
            raise TimeoutError("Fetch timed out.") from error
        if not block:
            break
        total += len(block)
        if total > limit:
            raise Unavailable("Response exceeds the size bound.")
        chunks.append(block)
    return b"".join(chunks)


def live_exchange(url, timeout, resolver, limit):
    """One HTTPS GET to a prechecked public address. Redirects are not followed."""
    normalised = check_destination(url, resolver)
    parts = urlsplit(normalised)
    host = parts.hostname
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    infos = [item for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM) if _global_ip(item[4][0])]
    # Re-resolve and refuse if the connected address set is not entirely public.
    addresses = [item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    refuse(addresses and all(_global_ip(item) for item in addresses) and infos)
    ip = infos[0][4][0]
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        "User-Agent: AbigailResearch/m3.4\r\n"
        "Accept: text/html,text/plain,application/xhtml+xml,application/pdf\r\n"
        "Accept-Encoding: identity\r\n"
        "Connection: close\r\n\r\n"
    ).encode()
    raw = socket.create_connection((ip, 443), timeout=timeout)
    try:
        raw.settimeout(timeout)
        tls = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        tls.settimeout(timeout)
        tls.sendall(request)
        data = _read_bounded(tls, limit + 8192)
    finally:
        raw.close()
    refuse(b"\r\n\r\n" in data)
    head, body = data.split(b"\r\n\r\n", 1)
    lines = head.decode("iso-8859-1", errors="replace").split("\r\n")
    status_line = lines[0].split()
    refuse(len(status_line) >= 2 and status_line[1].isdigit())
    headers = _header_map("\r\n".join(lines[1:]))
    if len(body) > limit:
        raise Unavailable("Response exceeds the size bound.")
    return {
        "status": int(status_line[1]),
        "location": headers.get("location", ""),
        "content_type": headers.get("content-type", ""),
        "body": body,
    }


def live_transport(timeout, resolver, limit):
    def transport(url):
        return live_exchange(url, timeout, resolver, limit)

    return transport


def system_resolver(host):
    return [item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]


def fetch_public(url, *, resolver, transport, limits, clock):
    """Fetch one public document. Each redirect is resolved and checked again."""
    current = check_destination(url, resolver)
    seen = []
    for hop in range(limits["redirects"] + 1):
        refuse(current not in seen)
        seen.append(current)
        try:
            response = transport(current)
        except TimeoutError as error:
            raise OSError("Fetch timed out.") from error
        status = response.get("status")
        if status in REDIRECTS:
            refuse(hop < limits["redirects"] and response.get("location"))
            current = check_destination(urljoin(current, response["location"]), resolver)
            continue
        refuse(status == 200)
        body = response.get("body")
        refuse(isinstance(body, (bytes, bytearray)) and len(body) <= limits["fetch_bytes"])
        ctype = str(response.get("content_type", "")).split(";", 1)[0].strip().lower()
        refuse(ctype in limits.get("content_types", CONTENT_TYPES))
        payload = bytes(body)
        text = ""
        truncated = False
        if ctype != PDF:
            decoded = payload.decode("utf-8", errors="replace")
            truncated = len(decoded) > STORED_TEXT_CHARS
            text = decoded[:STORED_TEXT_CHARS]
        return {
            "requested_url": inspect_url(url),
            "canonical_url": current,
            "status": 200,
            "content_type": ctype,
            "body": payload,
            "fingerprint": hashlib.sha256(payload).hexdigest(),
            "retrieved_at": clock(),
            "redirects": seen[:-1],
            "interpretable": ctype != PDF and bool(text.strip()),
            "text": text,
            "truncated": truncated,
            "untrusted": True,
        }
    raise Unavailable("Unavailable or outside the agreed scope.")
