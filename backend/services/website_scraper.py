import ipaddress
import socket
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup


MAX_RESPONSE_SIZE = 5 * 1024 * 1024
MAX_REDIRECTS = 5
REQUEST_TIMEOUT = 20


def validate_url(url: str):
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname:
        raise ValueError("Invalid website URL.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")

    if parsed.port and parsed.port not in {80, 443}:
        raise ValueError("Non-standard ports are not allowed.")

    hostname = parsed.hostname

    try:
        addresses = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror:
        raise ValueError("Website hostname could not be resolved.")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError(
                "Access to private or non-public network addresses is blocked."
            )

    return parsed


def check_robots_allowed(url: str, client: httpx.Client) -> None:
    parsed = validate_url(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    try:
        for redirect_count in range(MAX_REDIRECTS + 1):

            # Validate every robots.txt destination.
            validate_url(robots_url)

            with client.stream(
                "GET",
                robots_url,
                headers={
                    "User-Agent": "KubeAI-Enterprise/1.0 WebsiteIndexer"
                },
            ) as response:

                if response.status_code in {301, 302, 303, 307, 308}:
                    location = response.headers.get("location")

                    if not location:
                        raise ValueError(
                            "Invalid robots.txt redirect."
                        )

                    if redirect_count >= MAX_REDIRECTS:
                        raise ValueError(
                            "Too many robots.txt redirects."
                        )

                    robots_url = urljoin(robots_url, location)
                    continue

                if response.status_code == 404:
                    return

                response.raise_for_status()

                content = bytearray()

                for chunk in response.iter_bytes():
                    content.extend(chunk)

                    if len(content) > 512 * 1024:
                        raise ValueError(
                            "robots.txt exceeds the size limit."
                        )

            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.parse(
                bytes(content).decode(
                    "utf-8", errors="replace"
                ).splitlines()
            )

            if not parser.can_fetch(
                "KubeAI-Enterprise",
                url,
            ):
                raise ValueError(
                    "Website robots.txt policy does not allow "
                    "this page to be indexed."
                )

            return

        raise ValueError(
            "Unable to verify robots.txt policy."
        )

    except httpx.HTTPError as exc:
        raise ValueError(
            "Unable to verify website robots.txt policy. "
            "Website ingestion denied."
        ) from exc


def fetch_webpage(url: str) -> dict:
    current_url = url

    headers = {
        "User-Agent": "KubeAI-Enterprise/1.0 WebsiteIndexer",
        "Accept": "text/html,application/xhtml+xml",
    }

    with httpx.Client(
        timeout=REQUEST_TIMEOUT,
        follow_redirects=False,
        trust_env=False,
    ) as client:

        check_robots_allowed(current_url, client)

        for redirect_count in range(MAX_REDIRECTS + 1):

            validate_url(current_url)

            with client.stream(
                "GET",
                current_url,
                headers=headers,
            ) as response:

                if response.status_code in {301, 302, 303, 307, 308}:

                    location = response.headers.get("location")

                    if not location:
                        raise ValueError("Invalid website redirect.")

                    if redirect_count >= MAX_REDIRECTS:
                        raise ValueError("Too many website redirects.")

                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()

                content_type = response.headers.get(
                    "content-type", ""
                ).lower()

                if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                    raise ValueError("The URL does not return an HTML webpage.")

                content = bytearray()

                for chunk in response.iter_bytes():
                    content.extend(chunk)

                    if len(content) > MAX_RESPONSE_SIZE:
                        raise ValueError("Webpage exceeds the 5 MB limit.")

                final_url = str(response.url)
                encoding = response.encoding or "utf-8"
            break

        else:
            raise ValueError("Unable to retrieve webpage.")

    encoding = response.encoding or "utf-8"

    html = bytes(content).decode(
        encoding,
        errors="replace",
    )

    soup = BeautifulSoup(html, "html.parser")

    for element in soup([
        "script",
        "style",
        "noscript",
        "svg",
        "iframe",
        "nav",
        "footer",
        "header",
    ]):
        element.decompose()

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title
        else urlparse(final_url).netloc
    )

    main_content = soup.find("main") or soup.find("article") or soup.body or soup

    text = main_content.get_text(
        separator="\n",
        strip=True,
    )

    if len(text) < 100:
        raise ValueError(
            "Insufficient readable text was found on this webpage."
        )

    return {
        "url": final_url,
        "title": title[:200],
        "text": text,
        "content_size": len(content),
    }
