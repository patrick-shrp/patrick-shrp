"""The profile, drawn in AUVY's look: every panel on github.com/patrick-shrp is built here.

GitHub shows README images without web fonts, so every word is set in Satoshi
and outlined into paths, the way AUVY's own wordmark is. Satoshi's licence
keeps the font files out of a public repository, so this runs on HEL1 with the
fonts from AUVY's brand folder (AUVY_FONTS) and only the drawn SVGs are
committed. Each panel has a light cut on white and a dark cut on carbon. The
rules are AUVY's CLEAN.md: three sizes, weight 400, ink acts, crimson marks one
word, no kickers or numbering, space between blocks and hairlines in lists.

    uv pip install fonttools uharfbuzz && python scripts/build.py
"""

import os
import re

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
BRAND = os.path.join(ROOT, "scripts", "brand")
FONTS = os.environ.get("AUVY_FONTS", "/srv/outeva/outeva-app/companies/auvy-gmbh/ventures/auvy/fonts")

# The code left GitHub for AUVY Git on 11 Dec 2026.
AUVY_GIT_REPOS = 126  # `auvy-git repo list` on HEL1, 12 Dec 2026


# ── type: Satoshi, shaped and outlined ────────────────────
class Face:
    def __init__(self, file):
        path = os.path.join(FONTS, file)
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.upem = self.tt["head"].unitsPerEm
        self.cap = self.tt["OS/2"].sCapHeight / self.upem
        bp = BoundsPen(self.glyphs)
        self.glyphs[self.tt.getBestCmap()[ord("y")]].draw(bp)
        self.descender = -bp.bounds[1] / self.upem  # how far the y reaches under the baseline
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def run(self, s):
        buf = hb.Buffer()
        buf.add_str(s.replace("\u00a0", " "))  # a no-break space keeps words together in wrap(); Satoshi has no glyph for it
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        return [(self.tt.getGlyphName(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


FACE = {"regular": Face("Satoshi-Regular.otf"), "medium": Face("Satoshi-Medium.otf")}

# README images show at about 830 px of their 1280, so these land on auvy.ai's
# three sizes: heading 42 px, body 17 px, small 14 px.
HEAD, BODY, SMALL = 64, 26, 23
HEAD_TRACK = -0.015 * HEAD


def measure(face, s, size, tracking=0.0):
    f = FACE[face]
    return sum(a for _, a, _, _ in f.run(s)) * size / f.upem + tracking * max(0, len(s) - 1)


def text(face, s, x, y, size, fill, tracking=0.0):
    """Outlined path for `s`, baseline at y."""
    f = FACE[face]
    k = size / f.upem
    pen = SVGPathPen(f.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    cx = x
    for name, adv, dx, dy in f.run(s):
        f.glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, cx + dx * k, y - dy * k)))
        cx += adv * k + tracking
    d = pen.getCommands()
    return f'<path fill="{fill}" d="{d}"/>' if d else ""


def ctext(face, s, cx, y, size, fill, tracking=0.0):
    return text(face, s, cx - measure(face, s, size, tracking) / 2, y, size, fill, tracking)


def rtext(face, s, rx, y, size, fill, tracking=0.0):
    return text(face, s, rx - measure(face, s, size, tracking), y, size, fill, tracking)


def wrap(face, s, size, width, even=True):
    """Lines as even as the text allows: the narrowest measure that still needs no extra line (text-wrap: pretty)."""
    if not even:
        return _wrap(face, s, size, width)
    n = len(_wrap(face, s, size, width))
    lo, hi = width * 0.5, width
    while hi - lo > 2:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if len(_wrap(face, s, size, mid)) <= n else (mid, hi)
    return _wrap(face, s, size, hi)


def _wrap(face, s, size, width):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = (cur + " " + word).strip()
        if measure(face, trial, size) > width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines += [cur] if cur else []
    if len(lines) > 1 and len(lines[-1].split()) == 1:  # no word left alone on the last line
        *head, prev = lines[:-1]
        words = prev.split()
        lines = head + [" ".join(words[:-1]), words[-1] + " " + lines[-1]]
    return lines


# ── colour: AUVY's brand kit ──────────────────────────────
def mix(fg, bg, t):
    a = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(a, b))


CRIMSON = "#D41445"
CARBON, PAPER_INK = "#0B0B0C", "#F4F2EE"
THEMES = {
    "light": {"bg": "#FFFFFF", "ink": "#17181B", "ink2": "#52525B", "ink3": "#71717A", "rule": "#D4D4D8",
              "line": "#B4B4BB", "ring": mix("#17181B", "#FFFFFF", 0.42), "sync": "#0F766E", "freight": "#52525B",
              "wordmark": "auvy-wordmark-crimson-ink.svg"},
    "dark": {"bg": CARBON, "ink": PAPER_INK, "ink2": mix(PAPER_INK, CARBON, 0.74), "ink3": mix(PAPER_INK, CARBON, 0.5),
             "rule": mix(PAPER_INK, CARBON, 0.2), "line": mix(PAPER_INK, CARBON, 0.32), "ring": mix(PAPER_INK, CARBON, 0.42),
             "sync": mix("#0F766E", "#FFFFFF", 0.65), "freight": mix(PAPER_INK, CARBON, 0.6), "wordmark": "auvy-wordmark-crimson-white.svg"},
}


# ── frame ─────────────────────────────────────────────────
W, X0, X1 = 1280, 64, 1216


def svg(w, h, body, t, title, css=""):
    style = f"<style>{css}@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}" role="img" aria-label="{title}">'
            f"<title>{title}</title>{style}"
            f'<rect width="{w}" height="{h:.0f}" fill="{t["bg"]}"/>{body}</svg>\n')


def embed(file, x, y, h):
    """A brand file placed as it is: the logo comes from the files only."""
    src = open(os.path.join(BRAND, file)).read()
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    vw, vh = map(float, vb.split()[2:])
    inner = re.sub(r"<title>.*?</title>", "", re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", src, flags=re.S), flags=re.S)
    w = h * vw / vh
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{vb}">{inner}</svg>', w


def write(name, theme, content):
    with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w") as fh:
        fh.write(content)


def title_block(t, y, line, answer, catch=None, sub=None, sub_width=820):
    """auvy.ai's page head: the line in ink, the answer in grey, one word ruled in crimson, a body line under it."""
    b = []
    l1 = y + HEAD * FACE["regular"].cap
    b.append(ctext("regular", line, W / 2, l1, HEAD, t["ink"], HEAD_TRACK))
    if catch:
        start = W / 2 - measure("regular", line, HEAD, HEAD_TRACK) / 2
        cx = start + measure("regular", line[:line.index(catch)], HEAD, HEAD_TRACK) + HEAD_TRACK
        cw = measure("regular", catch, HEAD, HEAD_TRACK)
        ry = l1 + FACE["regular"].descender * HEAD + 7
        b.append(f'<rect x="{cx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="5" rx="2.5" fill="{CRIMSON}"/>')
    l2 = l1 + HEAD * (1.36 if catch else 1.14)
    b.append(ctext("regular", answer, W / 2, l2, HEAD, t["ink3"], HEAD_TRACK))
    y = l2
    if sub:
        y += 64
        for line_ in wrap("regular", sub, BODY, sub_width):
            b.append(ctext("regular", line_, W / 2, y, BODY, t["ink2"]))
            y += BODY * 1.5
        y -= BODY * 1.5
    return "".join(b), y


# ── the hero: the claim, who builds it, and what it connects ─
INPUTS = ["Mail", "Calendar", "Teams", "Files"]
DEPARTMENTS = ["Projects", "Accounting", "HR", "Procurement", "Logistics", "Legal"]
HERO_SUB = "I'm Patrick Schröppel, co-founder and managing director of AUVY\u00a0GmbH, the company that builds it for owner-led firms."
PROOF = "Live since 23 October 2026  ·  Gräfelfing near Munich  ·  Our own servers in Falkenstein and Helsinki"


def hero(t):
    b = []
    mark, _ = embed(t["wordmark"], X0, 52, 34)
    b.append(mark)
    head, y = title_block(t, 150, "The nervous system", "for your firm.", catch="nervous system", sub=HERO_SUB, sub_width=760)
    b.append(head)
    # the drawing: what the firm already uses runs into AUVY, and AUVY into every department
    top = y + 92
    b.append(rtext("medium", "What you already use", 330, top, SMALL, t["ink3"]))
    b.append(text("medium", "Every department", 950, top, SMALL, t["ink3"]))
    cy = top + 172
    sym_h = 112
    sym, sw = embed("auvy-symbol-crimson.svg", W / 2 - sym_h * 240 / 220 / 2, cy - sym_h / 2, sym_h)
    b.append(sym)
    # at its middle the A's ink runs from 25 to 96 of its 123 px box: the lines stop 8 px short of it
    lx, rx = W / 2 - sw / 2 + 17, W / 2 + sw / 2 - 19
    paths = []
    for i, name in enumerate(INPUTS):
        yy = cy + (i - (len(INPUTS) - 1) / 2) * 80
        b.append(rtext("regular", name, 330, yy + BODY * 0.36, BODY, t["ink"]))
        paths.append(f"M352 {yy:.1f} C 470 {yy:.1f}, {lx - 110:.1f} {cy:.1f}, {lx:.1f} {cy:.1f}")
        b.append(f'<circle cx="352" cy="{yy:.1f}" r="4.5" fill="{t["ink"]}"/>')
    for i, name in enumerate(DEPARTMENTS):
        yy = cy + (i - (len(DEPARTMENTS) - 1) / 2) * 48
        b.append(text("regular", name, 950, yy + BODY * 0.36, BODY, t["ink"]))
        paths.append(f"M{rx:.1f} {cy:.1f} C {rx + 110:.1f} {cy:.1f}, 810 {yy:.1f}, 928 {yy:.1f}")
        b.append(f'<circle cx="928" cy="{yy:.1f}" r="4.5" fill="{t["ink"]}"/>')
    b.insert(1, f'<path fill="none" stroke="{t["line"]}" stroke-width="1.5" d="{" ".join(paths)}"/>')
    # proof, in one quiet row under it
    py = cy + 3 * 48 + 96
    b.append(f'<rect x="{X0}" y="{py - 52:.1f}" width="{X1 - X0}" height="1.5" fill="{t["rule"]}"/>')
    b.append(ctext("regular", PROOF, W / 2, py, SMALL, t["ink3"]))
    return svg(W, py + 44, "".join(b), t,
               f"AUVY. The nervous system for your firm. {HERO_SUB} AUVY connects to mail, calendar, Teams and files and serves every department. {PROOF.replace('  ·  ', '. ')}.")


# ── the move: every repository from github.com to git.auvy.ai ─
MOVE_SUB = (f"Since 11 December 2026, {AUVY_GIT_REPOS} repositories live on git.auvy.ai, on our own servers in Helsinki. "
            "Every commit came along, so my GitHub contribution graph goes quiet.")


def move(t):
    b = []
    head, y = title_block(t, 64, "My code moved", "to AUVY Git.", sub=MOVE_SUB)
    b.append(head)
    ty = y + 150  # the route's centre line
    bw, bh = 150, 52
    # the two stations: github.com drawn as a hidden edge, git.auvy.ai solid
    b.append(f'<rect x="{X0 + 0.75}" y="{ty - bh / 2 + 0.75}" width="{bw - 1.5}" height="{bh - 1.5}" rx="4" fill="none" '
             f'stroke="{t["ink3"]}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    b.append(ctext("medium", "github.com", X0 + bw / 2, ty + SMALL * 0.36, SMALL, t["ink3"]))
    b.append(f'<rect x="{X1 - bw}" y="{ty - bh / 2}" width="{bw}" height="{bh}" rx="4" fill="{t["ink"]}"/>')
    b.append(ctext("medium", "git.auvy.ai", X1 - bw / 2, ty + SMALL * 0.36, SMALL, t["bg"]))
    b.append(text("regular", "until 11 Dec 2026", X0, ty - bh / 2 - 18, SMALL, t["ink3"]))
    b.append(rtext("regular", "since 11 Dec 2026", X1, ty - bh / 2 - 18, SMALL, t["ink"]))
    # the freight: one square per repository, three rows, a sync wave carrying them across
    rows, cell, gap = 3, 14, 5
    cols = -(-AUVY_GIT_REPOS // rows)
    pitch = cell + gap
    span = cols * pitch - gap
    sx = round(W / 2 - span / 2)
    # the track: dashed where the code was, solid where it lives now
    b.append(f'<line x1="{X0 + bw}" y1="{ty}" x2="{sx - 10}" y2="{ty}" stroke="{t["ink3"]}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    b.append(f'<rect x="{sx + span + 10}" y="{ty - 0.75}" width="{X1 - bw - sx - span - 10}" height="1.5" fill="{t["ink"]}"/>')
    top = ty - (rows * pitch - gap) / 2
    for c in range(cols):
        cells = "".join(f'<rect x="{sx + c * pitch}" y="{top + r * pitch:.1f}" width="{cell}" height="{cell}" rx="2"/>'
                        for r in range(rows) if c * rows + r < AUVY_GIT_REPOS)
        b.append(f'<g class="ride" fill="{t["freight"]}" style="animation-delay:{c * 0.06:.2f}s">{cells}</g>')
    # the dimension under them, as a drawing gives it
    bot = top + rows * pitch - gap
    dy = bot + 44
    for x in (sx, sx + span):
        b.append(f'<rect x="{x - 0.5}" y="{bot + 8}" width="1" height="{dy - bot}" fill="{t["ink3"]}"/>')
    b.append(f'<rect x="{sx}" y="{dy - 0.5}" width="{span}" height="1" fill="{t["ink3"]}"/>')
    for x, s in ((sx, 1), (sx + span, -1)):
        b.append(f'<path fill="{t["ink3"]}" d="M{x} {dy} l{12 * s} -4 v8 z"/>')
    label = f"{AUVY_GIT_REPOS} repositories"
    lw = measure("regular", label, SMALL)
    b.append(f'<rect x="{W / 2 - lw / 2 - 14:.1f}" y="{dy - 14}" width="{lw + 28:.1f}" height="28" fill="{t["bg"]}"/>')
    b.append(ctext("regular", label, W / 2, dy + SMALL * 0.36, SMALL, t["ink2"]))
    css = (f".ride{{animation:ride 5.2s linear infinite}}"
           f"@keyframes ride{{0%{{fill:{t['sync']}}}10%{{fill:{t['freight']}}}100%{{fill:{t['freight']}}}}}")
    return svg(W, dy + 64, "".join(b), t, f"My code moved to AUVY Git. {MOVE_SUB}", css)


# ── ventures, as auvy.ai's company page lists them ────────
VENTURES_SUB = ("Every field has its own friction, but the same core takes it away. So each venture gets its own customers, "
                "budget and owner, and shares the engine and the research with the others.")
VENTURES = [
    ("akolo", "exploring", None,
     "The structured platform for search funds and ETA teams: map a market, source targets, screen deals and reach the investment decision in one workspace."),
    ("ImTakt", "exploring", "imtakt.dev",
     "Real-time departures for bus and rail across Germany, with how often each train and connection actually held over the last 90 days. "
     "Agents get the same facts through a command line and a connector for AI assistants."),
    ("Outeva", "building", "outeva.com",
     "One desk for how a company grows: brand and naming, content, leads, meetings and booking, deals, contracts with signing, "
     "customers and revenue, with agents for the work that repeats."),
    ("HCP", "building", None,
     "An open format for installing agent capabilities. Each capability is a pack of three files that say what it can do, "
     "what it may do and how to run it, and one command runs it in any agent."),
    ("OpenPulse", "building", "openpulse.org",
     "One identity for people and agents, with realtime, payments, mail, video rooms and phone on the same @handle, "
     "built in with one SDK and run from one Console."),
]


def heading(t, line, answer, sub=None):
    head, y = title_block(t, 72, line, answer, sub=sub)
    return svg(W, y + 64, head, t, f"{line} {answer}" + (f" {sub}" if sub else ""))


def group(t, label):
    return svg(W, 76, text("medium", label, X0, 56, SMALL, t["ink3"]), t, label)


def venture(t, v, first):
    name, stage, site, summary = v
    b = [] if first else [f'<rect x="{X0}" y="1" width="{X1 - X0}" height="1.5" fill="{t["rule"]}"/>']
    b.append(text("medium", name, X0, 58, BODY, t["ink"]))
    b.append(text("regular", stage, X0 + measure("medium", name, BODY) + 14, 58, SMALL, t["ink3"]))
    if site:
        b.append(rtext("medium", site + " ↗", X1, 58, SMALL, t["ink"]))
    y = 100
    for line in wrap("regular", summary, BODY, 960, even=False):
        b.append(text("regular", line, X0, y, BODY, t["ink2"]))
        y += BODY * 1.5
    h = y - BODY * 1.5 + 40
    return svg(W, h, "".join(b), t, f"{name}, {stage}. {summary}")


# ── buttons: pills at their real size, ink for the one that acts ─
def button(t, label, primary):
    size, pad, h = 16, 24, 44
    w = round(measure("medium", label, size) + 2 * pad)
    fill, fg = (t["ink"], t["bg"]) if primary else (t["bg"], t["ink"])
    stroke = "" if primary else f' stroke="{t["ring"]}" stroke-width="1"'
    b = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{(h - 1) / 2}" fill="{fill}"{stroke}/>'
         + text("medium", label, pad, h / 2 + size * FACE["medium"].cap / 2, size, fg))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f"<title>{label}</title>{b}</svg>\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, t in THEMES.items():
        write("hero", name, hero(t))
        write("move", name, move(t))
        write("h-ventures", name, heading(t, "One company", "for each kind of friction.", VENTURES_SUB))
        for v in VENTURES:
            if v[0] == "HCP":
                write("g-protocols", name, group(t, "Protocols"))
            write(f"v-{v[0].lower()}", name, venture(t, v, first=(v[0] in ("akolo", "HCP"))))
        write("h-research", name, heading(t, "What I found,", "including what fell short."))
        write("b-walkthrough", name, button(t, "Book a walkthrough", True))
        write("b-mail", name, button(t, "Write to me", False))
        write("b-linkedin", name, button(t, "LinkedIn", False))
    print("built", len(os.listdir(OUT)), "files")


if __name__ == "__main__":
    main()
