"""Accessible static SVG, generated from observations with no external fonts or scripts."""

import math
from html import escape


def svg(path, title, caption, body, h):
    path.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{h}" viewBox="0 0 840 {h}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title><desc id="d">{escape(caption)}</desc>
<rect width="840" height="{h}" rx="12" fill="#101113"/>
<g fill="#f1f2f4" font-family="system-ui,sans-serif" font-size="14">
<text font-size="21" font-weight="600" x="28" y="40">{escape(title)}</text>
<text x="28" y="68" fill="#b6bec9">{escape(caption)}</text>
{body}
</g></svg>""")


def bars(path, title, caption, groups, legends):
    colors = ["#74d9c3", "#ada5f8", "#f6b875"]
    b = ""
    for i, label in enumerate(legends):
        x = 28 + i * 200
        b += f'<rect x="{x}" y="90" width="10" height="10" rx="2" fill="{colors[i]}"/><text x="{x + 17}" y="101">{escape(label)}</text>'
    y = 130
    high = max(v for _, nums in groups for v in nums)
    for label, nums in groups:
        b += f'<text x="28" y="{y + 13}">{escape(label)}</text>'
        for i, v in enumerate(nums):
            w = v * 520 / high
            b += f'<rect x="176" y="{y}" width="{w:.2f}" height="14" rx="2" fill="{colors[i]}"/><text x="808" y="{y + 13}" text-anchor="end">{v:,.2f}</text>'
            y += 23
        y += 15
    svg(path, title, caption, b, y + 10)


def line(path, title, caption, series):
    low = math.floor(min(series) / 10) * 10 - 5
    high = math.ceil(max(series) / 10) * 10 + 5
    b = ""
    for i in range(5):
        y = 105 + i * 47
        b += f'<path d="M80 {y}h720" stroke="#34373c"/><text x="62" y="{y + 4}" text-anchor="end">{high - (high - low) * i / 4:.1f}</text>'
    points = " ".join(
        f"{80 + 720 * i / (len(series) - 1):.1f},{105 + 188 * (high - v) / (high - low):.1f}"
        for i, v in enumerate(series)
    )
    b += (
        f'<polyline points="{points}" stroke="#74d9c3" stroke-width="2.5" fill="none"/>'
    )
    for i in [0, 4, 9, 14, 19]:
        b += (
            f'<text x="{80 + 720 * i / 19}" y="322" text-anchor="middle">{i + 1}</text>'
        )
    svg(path, title, caption, b, 350)
