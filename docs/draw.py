"""Draw the README pictures, once for light pages and once for dark. Usage: uv run docs/draw.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent
THEMES = {"light": dict(bg="#ffffff", card="#f6f8fa", line="#d0d7de", ink="#1f2328", soft="#59636e", blue="#257de0", orange="#f47230", grey="#c4ccd4", on="#ffffff"),
          "dark": dict(bg="#0d1117", card="#161b22", line="#30363d", ink="#f0f6fc", soft="#9198a1", blue="#338ced", orange="#e76624", grey="#4b535d", on="#ffffff")}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def write(x, y, s, size, fill, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>'


def page(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{body}</svg>\n')


def box(x, y, w, h, t, stroke=None, fill=None, thick=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill or t["card"]}" stroke="{stroke or t["line"]}" stroke-width="{thick}"/>'


def hero(t):
    b = f'<defs><marker id="m" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{t["soft"]}"/></marker></defs>'
    for y, who, one, two in ((14, "Report A", "Source control says there is", "no git repository."), (124, "Report B", "The terminal will not start", "after the update.")):
        b += box(10, y, 268, 92, t) + write(28, y + 25, who, 12, t["soft"], 600) + write(28, y + 51, one, 16, t["ink"], 500) + write(28, y + 73, two, 16, t["ink"], 500)
        b += f'<path d="M278 {y + 46} C 340 {y + 46}, 330 115, 374 115" fill="none" stroke="{t["soft"]}" stroke-width="1.5" marker-end="url(#m)"/>'
    b += box(376, 72, 178, 86, t, t["blue"], None, 1.8) + write(465, 108, "Same cause,", 17, t["ink"], 700, "middle") + write(465, 131, "different words?", 17, t["ink"], 700, "middle")
    b += f'<path d="M554 115 L 596 115" stroke="{t["soft"]}" stroke-width="1.5" marker-end="url(#m)"/>'
    b += box(598, 56, 252, 118, t) + write(616, 82, "What they share", 12, t["soft"], 600)
    b += write(616, 108, "VS Code 1.53 needs a newer", 16, t["ink"], 500) + write(616, 130, "system library than this", 16, t["ink"], 500) + write(616, 152, "Linux version has.", 16, t["ink"], 500)
    return page(860, 230, "Two bug reports in different words lead to one shared cause", b)


def pipeline(t):
    steps = [("New report", "title and text", 0), ("Search", "trained embeddings", 1), ("Read", "one-sentence summary", 1), ("Compare", "score the ten", 1), ("Rank", "best match first", 0)]
    under = ["", "5,740 → 10", "each report alone", "local 7B model", ""]
    b = f'<defs><marker id="m" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{t["soft"]}"/></marker></defs>'
    for i, ((a, c, main), u) in enumerate(zip(steps, under)):
        x = 10 + i * 172
        b += box(x, 12, 148, 66, t, t["blue"] if main else None, None, 1.6 if main else 1)
        b += write(x + 74, 40, a, 16, t["ink"], 700, "middle") + write(x + 74, 61, c, 12.5, t["soft"], 400, "middle") + write(x + 74, 99, u, 12.5, t["soft"], 500, "middle")
        if i < 4:
            b += f'<path d="M{x + 148} 45 L {x + 170} 45" stroke="{t["soft"]}" stroke-width="1.5" marker-end="url(#m)"/>'
    return page(856, 112, "The pipeline: search, read, compare, rank", b)


def outcomes(t):
    saved = {s["id"]: s for s in json.loads((HERE.parent / "evals/results.json").read_text())["systems"]}
    rows = [(k, n) for k, n in (("keywords", "Keyword search"), ("meaning", "Search by meaning"), ("tuned", "Trained search"), ("summary", "Search + summary"),
                                ("tuned_summary", "Trained search + summary"), ("claude_full", "Search + Claude, full text")) if k in saved]
    b, left, width = "", 214, 600
    for i, (c, n) in enumerate((("blue", "Right match first"), ("grey", "In the top 10, not first"), ("orange", "Not in the top 10"))):
        x = left + i * 190
        b += f'<rect x="{x}" y="8" width="12" height="12" rx="3" fill="{t[c]}"/>' + write(x + 18, 18.5, n, 13, t["soft"])
    for i, (k, name) in enumerate(rows):
        place, y, x = saved[k]["place"], 36 + i * 34, left
        first, ten = sum(p == 1 for p in place), sum(p is not None and p <= 10 for p in place)
        b += write(left - 12, y + 17, name, 14, t["ink"], 500, "end")
        for c, n in (("blue", first), ("grey", ten - first), ("orange", len(place) - ten)):
            w = width * n / len(place)
            ink = t["on"] if c != "grey" else t["ink"]
            b += f'<rect x="{x:.1f}" y="{y}" width="{w - 2:.1f}" height="24" rx="4" fill="{t[c]}"/>' + write(f"{x + w / 2 - 1:.1f}", y + 17, n, 13, ink, 600, "middle")
            x += w
    return page(824, 44 + len(rows) * 34, f"Where the right match landed in {len(place)} cases, by method", b)


if __name__ == "__main__":
    for name, draw in (("hero", hero), ("pipeline", pipeline), ("outcomes", outcomes)):
        for theme, t in THEMES.items():
            (HERE / f"{name}-{theme}.svg").write_text(draw(t))
    print("drawn")
