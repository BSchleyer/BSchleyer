#!/usr/bin/env python3
"""Build a live routing card for AS215147 from RIPEstat and write it as SVG.

Writes assets/network-dark.svg and assets/network-light.svg.
Uses only the Python standard library, so the GitHub Action needs no installs.

    python scripts/network_card.py               # fetch live data from RIPEstat
    python scripts/network_card.py --sample      # use built-in sample data (offline test)
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ASN = 215147
API = "https://stat.ripe.net/data/{endpoint}/data.json"
SOURCE_APP = "bschleyer-github-profile"
MAX_PREFIX_ROWS = 8
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"


# ---------------------------------------------------------------- data

def ripestat(endpoint: str, **params: str) -> dict:
    params["sourceapp"] = SOURCE_APP
    url = API.format(endpoint=endpoint) + "?" + urllib.parse.urlencode(params)
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": SOURCE_APP})
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.load(resp)
            if payload.get("status") != "ok":
                raise RuntimeError(f"{endpoint}: status {payload.get('status')}")
            return payload["data"]
        except Exception as err:  # noqa: BLE001 - retry any network/API error
            last_err = err
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"RIPEstat {endpoint} failed: {last_err}")


def fetch_live() -> dict:
    resource = f"AS{ASN}"
    overview = ripestat("as-overview", resource=resource)
    prefixes = [p["prefix"] for p in ripestat("announced-prefixes", resource=resource)["prefixes"]]
    nb = ripestat("asn-neighbours", resource=resource)
    counts = nb.get("neighbour_counts", {})

    rpki = {}
    for prefix in prefixes:
        try:
            rpki[prefix] = ripestat("rpki-validation", resource=resource, prefix=prefix)["status"]
        except RuntimeError:
            rpki[prefix] = "unknown"

    return {
        "holder": overview.get("holder") or "",
        "prefixes": prefixes,
        "rpki": rpki,
        # RIPEstat: "left" = seen before us in AS paths (upstream side),
        # "right" = seen after us (downstream side), "unique" = all neighbours.
        "upstreams": counts.get("left", 0),
        "downstreams": counts.get("right", 0),
        "neighbours": counts.get("unique", len(nb.get("neighbours", []))),
    }


def sample_data() -> dict:
    prefixes = ["2a0e:b107:1a00::/40", "2a0e:b107:1a80::/44", "185.0.2.0/24", "2a0e:b107:1b00::/48"]
    return {
        "holder": "Schleyer-EDV Schleyer-EDV UG",
        "prefixes": prefixes,
        "rpki": {prefixes[0]: "valid", prefixes[1]: "valid", prefixes[2]: "unknown", prefixes[3]: "invalid"},
        "upstreams": 6,
        "downstreams": 4,
        "neighbours": 12,
    }


def sort_prefixes(prefixes: list[str]) -> list[str]:
    def key(p: str):
        net = ipaddress.ip_network(p, strict=False)
        return (net.version, net.prefixlen, int(net.network_address))
    return sorted(prefixes, key=key)


# ---------------------------------------------------------------- svg

THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "tile": "#161b22",
        "text": "#e6edf3", "muted": "#8b949e", "accent": "#58a6ff",
        "valid": "#3fb950", "invalid": "#f85149", "unknown": "#8b949e",
    },
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "tile": "#f6f8fa",
        "text": "#1f2328", "muted": "#59636e", "accent": "#0969da",
        "valid": "#1a7f37", "invalid": "#cf222e", "unknown": "#6e7781",
    },
}

FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
WIDTH = 840


def render(data: dict, theme: str, now: datetime) -> str:
    c = THEMES[theme]
    prefixes = sort_prefixes(data["prefixes"])
    v4 = sum(1 for p in prefixes if ":" not in p)
    v6 = len(prefixes) - v4
    shown = prefixes[:MAX_PREFIX_ROWS]
    hidden = len(prefixes) - len(shown)

    pad = 28
    tiles_y = 76
    tile_h = 74
    list_y = tiles_y + tile_h + 40
    row_h = 26
    rows = len(shown) + (1 if hidden else 0)
    footer_y = list_y + 22 + max(rows, 1) * row_h + 18
    height = footer_y + 24

    out: list[str] = []
    add = out.append
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-label="AS{ASN} live routing overview">')
    add(f'<style>text{{font-family:{FONT};}}</style>')
    add(f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" '
        f'fill="{c["bg"]}" stroke="{c["border"]}"/>')

    # header
    add(f'<circle cx="{pad + 5}" cy="38" r="5" fill="{c["valid"]}"/>')
    add(f'<text x="{pad + 18}" y="43" font-size="17" font-weight="700" fill="{c["text"]}">'
        f'AS{ASN}</text>')
    add(f'<text x="{pad + 100}" y="43" font-size="13" fill="{c["muted"]}">'
        f'live routing · {escape(short_holder(data["holder"]))}</text>')

    # stat tiles
    stats = [
        ("IPv4 prefixes", v4), ("IPv6 prefixes", v6),
        ("neighbours", data["neighbours"]),
        ("upstream side", data["upstreams"]), ("downstream side", data["downstreams"]),
    ]
    gap = 12
    tile_w = (WIDTH - 2 * pad - gap * (len(stats) - 1)) / len(stats)
    for i, (label, value) in enumerate(stats):
        x = pad + i * (tile_w + gap)
        add(f'<rect x="{x:.1f}" y="{tiles_y}" width="{tile_w:.1f}" height="{tile_h}" rx="8" '
            f'fill="{c["tile"]}" stroke="{c["border"]}"/>')
        add(f'<text x="{x + 14:.1f}" y="{tiles_y + 38}" font-size="26" font-weight="700" '
            f'fill="{c["text"]}">{value}</text>')
        add(f'<text x="{x + 14:.1f}" y="{tiles_y + 60}" font-size="12" fill="{c["muted"]}">'
            f'{label}</text>')

    # prefix list
    add(f'<text x="{pad}" y="{list_y}" font-size="12" fill="{c["muted"]}" '
        f'letter-spacing="1">ANNOUNCED PREFIXES · RPKI</text>')
    y = list_y + 22
    if not shown:
        add(f'<text x="{pad}" y="{y + 16}" font-size="14" fill="{c["muted"]}">'
            f'no prefixes visible right now</text>')
    for prefix in shown:
        status = data["rpki"].get(prefix, "unknown")
        if status.startswith("invalid"):
            status = "invalid"
        color = c.get(status, c["unknown"])
        add(f'<text x="{pad}" y="{y + 17}" font-size="14" fill="{c["text"]}">{escape(prefix)}</text>')
        badge_w = 70
        bx = WIDTH - pad - badge_w
        add(f'<rect x="{bx}" y="{y + 3}" width="{badge_w}" height="20" rx="10" fill="none" '
            f'stroke="{color}"/>')
        add(f'<text x="{bx + badge_w / 2}" y="{y + 17}" font-size="11" text-anchor="middle" '
            f'fill="{color}">{escape(status)}</text>')
        add(f'<line x1="{pad}" y1="{y + row_h - 1}" x2="{WIDTH - pad}" y2="{y + row_h - 1}" '
            f'stroke="{c["border"]}" stroke-dasharray="2 4"/>')
        y += row_h
    if hidden:
        add(f'<text x="{pad}" y="{y + 17}" font-size="13" fill="{c["muted"]}">'
            f'+ {hidden} more</text>')

    # footer
    stamp = now.strftime("%Y-%m-%d %H:%M UTC")
    add(f'<text x="{pad}" y="{footer_y}" font-size="11" fill="{c["muted"]}">'
        f'updated {stamp} · data: RIPEstat (RIS)</text>')
    add(f'<text x="{WIDTH - pad}" y="{footer_y}" font-size="11" text-anchor="end" '
        f'fill="{c["accent"]}">bgp.tools/as/{ASN}</text>')
    add('</svg>')
    return "\n".join(out) + "\n"


def short_holder(holder: str) -> str:
    # RIPEstat returns "HANDLE - Org Name"; keep the readable part.
    name = holder.split(" - ", 1)[-1].strip()
    # Some holders repeat the handle: "Schleyer-EDV Schleyer-EDV UG" -> "Schleyer-EDV UG"
    first, _, rest = name.partition(" ")
    if rest.startswith(first):
        name = rest
    return name if len(name) <= 48 else name[:47] + "…"


# ---------------------------------------------------------------- main

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="use offline sample data")
    args = parser.parse_args()

    try:
        data = sample_data() if args.sample else fetch_live()
    except Exception as err:  # noqa: BLE001
        # Keep the last good SVGs instead of committing a broken card.
        print(f"error: {err}", file=sys.stderr)
        return 1

    now = datetime.now(timezone.utc)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        path = OUT_DIR / f"network-{theme}.svg"
        path.write_text(render(data, theme, now), encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
