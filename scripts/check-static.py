#!/usr/bin/env python3
"""Validate Sylva's self-contained static site without external dependencies."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import sys

ROOT = Path(__file__).resolve().parent.parent
HTML_FILES = [ROOT / "index.html"] + sorted((ROOT / "sylva-assets").glob("*.html"))


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.csp = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = True
        for key in ("src", "href"):
            value = attrs.get(key)
            if value:
                self.refs.append((tag, key, value))


def check_file(path: Path) -> list[str]:
    errors = []
    parser = Assets()
    parser.feed(path.read_text(encoding="utf-8"))
    if not path.stat().st_size:
        errors.append(f"{path.relative_to(ROOT)}: empty file")
    for tag, key, value in parser.refs:
        if value.startswith(("data:", "#", "mailto:")):
            continue
        parsed = urlparse(value)
        if parsed.scheme in ("http", "https", "//"):
            if key == "href" and tag == "a":
                continue
            errors.append(f"{path.relative_to(ROOT)}: remote {key} not allowed: {value}")
            continue
        target = (path.parent / parsed.path).resolve()
        if not str(target).startswith(str(ROOT)):
            errors.append(f"{path.relative_to(ROOT)}: path escapes site root: {value}")
        elif not target.is_file():
            errors.append(f"{path.relative_to(ROOT)}: missing local target: {value}")
    if path == ROOT / "index.html" and not parser.csp:
        errors.append("index.html: missing Content-Security-Policy meta tag")
    return errors


def main() -> int:
    errors = []
    for path in HTML_FILES:
        errors.extend(check_file(path))
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Checked {len(HTML_FILES)} HTML files; all local assets exist and no remote subresources are referenced.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
