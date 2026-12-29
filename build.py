#!/usr/bin/env python3
"""
Northeast Fight Promotion static site builder.

Assembles src/pages/*.html into flat HTML files at the project root using the
shared chrome in src/partials/. Run it after editing anything under src/:

    python3 build.py

Each page in src/pages/ starts with a JSON config comment:

    <!--{"slug": "events", "title": "...", "desc": "..."}-->

Body text can pull in any partial with {{> name}}, for example:
    {{> notify}}    the "be first to know" CTA band

The ticket overlay (src/partials/tickets.html) goes on every page
automatically, because the header carries a Buy Tickets button. Any link
with data-tickets opens it.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PARTIALS = ROOT / "src" / "partials"
PAGES = ROOT / "src" / "pages"

# ---- site-wide values -------------------------------------------------------
SITE = {
    # EDIT ME: the inbox every form on the site sends to
    "INBOX": "northeastfightpromotions@gmail.com",
    # Web3Forms access key for that inbox. Not a secret: it can only send
    # form submissions to the inbox it was issued for.
    "FORM_KEY": "33906421-7b0c-4e48-bcbb-ed44cda7f1c4",
    # The TicketSpice page. Every ticket CTA and the overlay point here, so
    # this is the only line to change when a new card goes on sale.
    "TICKETS": "https://northeastfightpromotions.ticketspice.com/northeast-fight-promotion-2",
}

CONFIG_RE = re.compile(r"^\s*<!--(\{.*?\})-->\s*", re.S)
INCLUDE_RE = re.compile(r"\{\{>\s*([a-z0-9_-]+)\s*\}\}")


def partial(name: str) -> str:
    return (PARTIALS / f"{name}.html").read_text()


def fill(text: str, **extra) -> str:
    values = dict(SITE, **extra)
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def mark_active(html: str, slug: str) -> str:
    """Flag the current page in both nav menus."""
    target = f'href="{slug}.html"'
    return html.replace(target, f'{target} aria-current="page"')


def fingerprint(html: str) -> str:
    """Stamp the CSS and JS links with a hash of their contents.

    GitHub Pages lets browsers reuse these files for a while, so after a
    change returning visitors kept running the old script and seeing the old
    styles. A query string that changes whenever the file changes makes the
    browser fetch the new one straight away.
    """
    import hashlib
    for rel in ("assets/css/site.css", "assets/js/site.js"):
        digest = hashlib.sha1((ROOT / rel).read_bytes()).hexdigest()[:10]
        html = html.replace(f'"{rel}"', f'"{rel}?v={digest}"')
    return html


def build_page(path: pathlib.Path) -> str:
    raw = path.read_text()
    match = CONFIG_RE.match(raw)
    if not match:
        sys.exit(f"{path.name}: missing leading <!--{{...}}--> config block")
    cfg = json.loads(match.group(1))
    body = raw[match.end():]

    body = INCLUDE_RE.sub(lambda m: partial(m.group(1)), body)
    body = fill(body)

    # Pages other than the home page link the header CTA back to the home anchor
    notify = "#notify" if cfg.get("notify_local", True) else "index.html#notify"

    html = "".join([
        fill(partial("head"), TITLE=cfg["title"], DESC=cfg["desc"]),
        fill(partial("header"), NOTIFY=notify),
        body,
        fill(partial("tickets")),
        fill(partial("footer"), NOTIFY=notify),
    ])

    html = mark_active(html, cfg["slug"])
    html = fingerprint(html)
    out = ROOT / f"{cfg['slug']}.html"
    out.write_text(html)
    return out.name


def main() -> None:
    if not PAGES.exists():
        sys.exit("src/pages/ not found")
    built = sorted(build_page(p) for p in PAGES.glob("*.html"))
    print(f"built {len(built)} pages: " + ", ".join(built))


if __name__ == "__main__":
    main()
