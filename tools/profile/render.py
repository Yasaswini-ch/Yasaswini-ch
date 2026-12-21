"""Renders the profile README's SVG slices into assets/.

Every slice is part of one continuous console frame. Run fetch.py first to refresh
data/*.json; this script only reads those files and draws.

Every slice is W wide, a multiple of 40px tall (so the grid lines up across slices),
and draws the same side rails; only the first slice has the top edge and title bar,
only the last one closes the frame.
"""
import os, base64, datetime, hashlib, html, io, json, math, pathlib, re, textwrap

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = HERE / "data"
OUT = ROOT / "assets"
FONT_DIR = HERE / "fonts"
CYAN, MAGENTA, GREEN = "#00d9ff", "#ff2bd6", "#3fb950"
USER_NAME = "Yasaswini-ch"
AMBER, VIOLET = "#e3b341", "#bc8cff"
PURPLE = "#a78bfa"        # the whale's own accent
W, M = 880, 16            # slice width, transparent side margin (room for the glow)
FL, FR = M, W - M         # frame left / right
X = 52                    # text left edge
e = html.escape


def visible(markup):
    """The characters a piece of SVG markup actually displays (so the font subset never misses one)."""
    return html.unescape(re.sub(r"<[^>]+>", "", markup))


def faces(text, weights=(400, 700)):
    text += "0123456789"
    out = []
    for w in weights:
        f = TTFont(FONT_DIR / f"jetbrains-mono-latin-{w}-normal.woff2", recalcTimestamp=False)  # fixed timestamp keeps output byte-identical between runs
        o = subset.Options(); o.flavor = "woff2"; o.layout_features = []
        s = subset.Subsetter(o); s.populate(text=text); s.subset(f)
        b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
        out.append(f"@font-face{{font-family:'JBM';font-weight:{w};src:url(data:font/woff2;base64,"
                   f"{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}")
    return "".join(out)


BASE_CSS = f"""text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px}}
.dim{{fill:#8b949e}}.cy{{fill:{CYAN}}}.fg{{fill:#c9d1d9}}.gr{{fill:{GREEN}}}.wh{{fill:#f0fbff}}
@keyframes fadein{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.ln{{animation:fadein .35s ease-out both}}
.cursor{{animation:blink 1.05s step-end infinite}}
.dot{{animation:pulse 2s ease-in-out infinite}}"""

DEFS = f"""<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>"""


def slice_svg(h, body, *, title, desc, text, top=False, bottom=False, css="", defs="", weights=(400, 700)):
    assert h % 40 == 0, h
    y0 = M if top else 0
    y1 = h - M if bottom else h
    rails = f"M{FL} {y0}V{y1}M{FR} {y0}V{y1}"
    if top:
        rails += f"M{FL} {y0}H{FR}"
    if bottom:
        rails += f"M{FL} {y1}H{FR}"
    gy0 = y0 if top else -40
    gy1 = y1 if bottom else h + 40
    glow = f"M{FL} {gy0}V{gy1}M{FR} {gy0}V{gy1}" + (f"M{FL} {y0}H{FR}" if top else "") + (f"M{FL} {y1}H{FR}" if bottom else "")
    corners = ""
    if top:
        corners += f'<path d="M{FL-7} {y0+18}V{y0-7}H{FL+18}"/><path d="M{FR-18} {y0-7}H{FR+7}V{y0+18}"/>'
    if bottom:
        corners += f'<path d="M{FL-7} {y1-18}V{y1+7}H{FL+18}"/><path d="M{FR-18} {y1+7}H{FR+7}V{y1-18}"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
{defs}
</defs>
<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="#03040a"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="url(#grid)"/>
{body}
<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
<g fill="none" stroke="{CYAN}" stroke-width="2">{corners}</g>
</svg>
'''


def heading(y, name, counter, c=CYAN):
    return f'''<text x="{X}" y="{y}" font-weight="700" fill="{c}" filter="url(#g)" opacity=".8" style="font-size:20px">~/</text>
<text x="{X}" y="{y}" font-weight="700" style="font-size:20px"><tspan fill="{c}">~/</tspan><tspan class="wh">{e(name)}</tspan></text>
<text x="{FR-36}" y="{y}" text-anchor="end" letter-spacing="2" fill="#6e7681" style="font-size:12px">{e(counter)}</text>
<line x1="{X}" y1="{y+14}" x2="{FR-36}" y2="{y+14}" stroke="{c}" stroke-opacity=".4"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{c}" stroke-width="2"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{c}" stroke-width="3" filter="url(#g)"/>'''


def stagger(rows, y0, lh, delay0=0.15, step=0.12):
    """rows: markup strings with {y}, or None for a small spacer. Returns (markup, next_y)."""
    out, y, i = [], y0, 0
    for r in rows:
        if r is None:
            y += 14; continue
        i += 1
        out.append(f'<g class="ln" style="animation-delay:{delay0 + i*step:.2f}s">' + r.replace("{y}", str(y)) + "</g>")
        y += lh
    return "\n".join(out), y


def up40(v):
    return int(math.ceil(v / 40) * 40)


# ─────────────────────────────── header ───────────────────────────────
def build_header():
    bar_left, bar_right = "SYS://YASASWINI-CH // NODE:INDIA", "ONLINE · ALL SYSTEMS NOMINAL"
    name = "YASASWINI CHEBOLU"
    lines = ["AI / ML engineer · open-source contributor", "B.Tech CS & ML, building ML for biology and climate",
             "NASA Space Apps finalist · ML Lead @ GDG"]
    text = bar_left + bar_right + name + "$ whoami>>" + "".join(lines)
    h = 360
    css = f"""@keyframes type{{from{{width:0}}}}
@keyframes flicker{{0%{{opacity:0}}10%{{opacity:1}}14%{{opacity:.2}}22%{{opacity:1}}30%{{opacity:.4}}40%,100%{{opacity:1}}}}
@keyframes gm{{0%,92%,100%{{transform:translate(0,0)}}93%{{transform:translate(5px,-1px)}}95%{{transform:translate(-3px,1px)}}97%{{transform:translate(2px,0)}}}}
@keyframes gc{{0%,92%,100%{{transform:translate(0,0)}}93%{{transform:translate(-5px,1px)}}95%{{transform:translate(4px,-1px)}}97%{{transform:translate(-2px,0)}}}}
.typing{{animation:type .7s steps(8) .3s both}}
.name{{animation:flicker .9s linear 1.1s both}}
.gm{{animation:gm 6s linear 2s infinite}}.gc{{animation:gc 6s linear 2s infinite}}"""
    defs = f"""<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".2"/></pattern>
<filter id="tglow" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="sglow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="3"/></filter>
<clipPath id="typeclip"><rect class="typing" x="{X}" y="80" width="140" height="30"/></clipPath>"""
    dotx = FR - 20 - len(bar_right) * 8.2 - 16
    rows = [f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[0])}</text>',
            f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[1])}</text>',
            f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[2])}</text>']
    desc_lines, _ = stagger(rows, 218, 24, delay0=1.75, step=0.25)
    body = f'''<rect x="{FL}" y="{M}" width="{FR-FL}" height="34" fill="{CYAN}" fill-opacity=".08"/>
<line x1="{FL}" y1="{M+34}" x2="{FR}" y2="{M+34}" stroke="{CYAN}" stroke-opacity=".5"/>
<text x="{FL+16}" y="{M+22}" letter-spacing="1" class="cy" style="font-size:12px">{e(bar_left)}</text>
<text x="{FR-20}" y="{M+22}" letter-spacing="1" class="dim" text-anchor="end" style="font-size:12px">{e(bar_right)}</text>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}"/>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}" filter="url(#sglow)"/>
<g clip-path="url(#typeclip)"><text x="{X}" y="102" class="dim"><tspan class="gr">$</tspan> whoami</text></g>
<g class="name" font-weight="800" letter-spacing="2" style="font-size:56px">
<text x="{X}" y="172" fill="{CYAN}" opacity=".55" filter="url(#tglow)" style="font-size:56px">{name}</text>
<g class="gm"><text x="{X+3}" y="172" fill="{MAGENTA}" opacity=".75" style="font-size:56px">{name}</text></g>
<g class="gc"><text x="{X-3}" y="172" fill="{CYAN}" opacity=".85" style="font-size:56px">{name}</text></g>
<text x="{X}" y="172" fill="#f0fbff" style="font-size:56px">{name}</text>
</g>
{desc_lines}
<g class="ln" style="animation-delay:2.8s">
<text x="{X}" y="304" class="gr">$</text>
<rect class="cursor" x="{X+18}" y="291" width="10" height="17" fill="{CYAN}"/>
<rect class="cursor" x="{X+18}" y="291" width="10" height="17" fill="{CYAN}" filter="url(#sglow)"/>
</g>
<rect x="{FL}" y="{M+35}" width="{FR-FL}" height="{h-M-35}" fill="url(#scan)"/>'''
    return slice_svg(h, body, title="Yasaswini Chebolu",
                     desc="AI and ML engineer and open-source contributor. B.Tech in CS and ML, building ML for biology and climate. "
                          "NASA Space Apps finalist, ML Lead at GDG.",
                     text=text, top=True, css=css, defs=defs, weights=(400, 700, 800))


# ─────────────────────────────── footer ───────────────────────────────
def build_footer():
    h = 80
    text = "$ exit connection to Yasaswini-ch closed. // EOF"
    body = f'''<text x="{X}" y="30" class="dim"><tspan class="gr">$</tspan> exit</text>
<text x="{X}" y="52" class="dim">connection to <tspan class="cy">Yasaswini-ch</tspan> closed. <tspan fill="#484f58">// EOF</tspan></text>'''
    return slice_svg(h, body, title="End of profile", desc="Connection closed.", text=text, bottom=True)



# ────────────────────────────── projects ──────────────────────────────
HW = W // 2   # half-slice width (440, a multiple of 40 so the grid stays aligned)


def half_slice(h, side, body, *, title, desc, text, weights=(400, 700)):
    """Left or right half of a full-width row; only its outer side has a rail."""
    assert h % 40 == 0
    rx = FL if side == "L" else HW - M
    bx0, bx1 = (FL, HW) if side == "L" else (0, HW - M)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{HW}" height="{h}" viewBox="0 0 {HW} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
</defs>
<path d="M{rx} -40V{h+40}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="#03040a"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="url(#grid)"/>
{body}
<path d="M{rx} 0V{h}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
</svg>
'''


PROJECTS = [
    dict(slug="Development-of-AI-Based-Startup-Idea-Validator-with-Market-Analysis-Assistance", file="affinity", name="Affinity",
         url="https://github.com/Yasaswini-ch/Development-of-AI-Based-Startup-Idea-Validator-with-Market-Analysis-Assistance",
         tag="MULTI-AGENT AI · LIVE APP", tagc=CYAN, c=CYAN, stars=0, featured=True,
         stack="Python · FastAPI · React · LangGraph · CrewAI · PostgreSQL",
         metrics=[("679", "TESTS"), ("17", "STEPS"), ("8", "TABS")],
         desc="Evidence-grounded startup idea validation. A multi-agent pipeline searches the live web, then builds an 8-tab dossier with every claim labelled Grounded or Inferred."),
    dict(slug="snap-safe-india", name="Snap Safe India", url="https://github.com/Yasaswini-ch/snap-safe-india",
         tag="PRIVACY AGENT", tagc=MAGENTA, c=MAGENTA, stars=1, stack="Python · Web · Telegram bot",
         desc="Finds what gives you away in a photo (Aadhaar, plates, UPI), hides only that, and checks again. Telugu, Hindi, Tamil."),
    dict(slug="Fire-harmonize", name="Fire Harmonize", url="https://github.com/Yasaswini-ch/Fire-harmonize",
         tag="NASA SPACE APPS 2026", tagc=AMBER, c=AMBER, stars=0, stack="JavaScript · NASA FIRMS · MODIS",
         desc="Harmonized MODIS and VIIRS active-fire records from NASA FIRMS, with a burning-activity calendar for any area."),
    dict(slug="reykjanes-sar-analysis", name="Reykjanes SAR", url="https://github.com/Yasaswini-ch/reykjanes-sar-analysis",
         tag="NASA SPACE APPS 2025", tagc=VIOLET, c=VIOLET, stars=0, stack="Python · SAR · Geospatial",
         desc="Volcano monitoring with radar: SAR data processing and geological change detection around Reykjanes."),
    dict(slug="kachra-satya", name="Kachra Satya", url="https://github.com/Yasaswini-ch/kachra-satya",
         tag="CODE FOR A BILLION", tagc=GREEN, c=GREEN, stars=0, stack="Python · Flask · PostgreSQL",
         desc="Every waste promise deserves a receipt. Checks official waste figures against their source pages."),
]
CARD_H = 200


def build_projects_head():
    h = 120
    body = heading(44, "projects", "// 05", MAGENTA) + f'''
<g class="ln" style="animation-delay:.2s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ls -l ~/projects</text></g>'''
    return slice_svg(h, body, title="Projects", desc="Projects", text="~/projects// 05$ ls -l")


def build_feature_card(p, stars=None):
    """Full-width card for the headline project."""
    c = p.get("c", CYAN)
    n = stars.get(p["slug"], p["stars"]) if stars else p["stars"]
    x0, y0, cw, ch, pad, cut = X, 12, FR - 36 - X, 176, 20, 16
    tx = x0 + pad
    box = f"M{x0} {y0}H{x0+cw-cut}L{x0+cw} {y0+cut}V{y0+ch}H{x0+cut}L{x0} {y0+ch-cut}Z"
    lines = textwrap.wrap(p["desc"], 56)
    assert len(lines) <= 3, lines
    tag_w = len(p["tag"]) * 7.6 + 16
    title_w = len(p["name"]) * 12.2
    desc = "\n".join(f'<text x="{tx}" y="{y0+92 + i*20}" class="fg" style="font-size:13px">{e(l)}</text>' for i, l in enumerate(lines))
    # metric blocks on the right
    mx0, mw = x0 + cw - pad - 3 * 96, 96
    mets = []
    for k, (num, lab) in enumerate(p["metrics"]):
        mx = mx0 + k * mw
        mets.append(f'''<path d="M{mx} {y0+34}V{y0+104}" stroke="{c}" stroke-opacity=".3"/>
<text x="{mx+14}" y="{y0+72}" font-weight="700" fill="{c}" filter="url(#g)" opacity=".55" style="font-size:30px">{e(num)}</text>
<text x="{mx+14}" y="{y0+72}" font-weight="700" fill="{c}" style="font-size:30px">{e(num)}</text>
<text x="{mx+14}" y="{y0+92}" letter-spacing="1.5" class="dim" style="font-size:10.5px">{e(lab)}</text>''')
    star = f'<path transform="translate({x0+cw-pad-len(str(n))*7.2-22} {y0+146}) scale(.55)" d="M10 0l2.9 6.6 7.1.6-5.4 4.7 1.6 7L10 15.2 3.8 18.9l1.6-7L0 7.2l7.1-.6z" fill="#e3b341"/>'
    body = f'''<g class="ln" style="animation-delay:.3s">
<path d="{box}" fill="{c}" fill-opacity=".04"/>
<path d="{box}" fill="none" stroke="{c}" stroke-opacity=".45"/>
<path d="M{x0+cw-cut} {y0}L{x0+cw} {y0+cut}" stroke="{c}" stroke-width="2"/>
<text x="{tx}" y="{y0+36}" font-weight="700" fill="{c}" filter="url(#g)" opacity=".6" style="font-size:21px">{e(p["name"])}</text>
<text x="{tx}" y="{y0+36}" font-weight="700" fill="{c}" style="font-size:21px">{e(p["name"])}</text>
<path d="M{tx+title_w+12} {y0+32}l8-8M{tx+title_w+14} {y0+24}h6v6" fill="none" stroke="{c}" stroke-width="1.6"/>
<rect x="{tx}" y="{y0+50}" width="{tag_w}" height="18" fill="none" stroke="{c}" stroke-opacity=".8"/>
<text x="{tx+8}" y="{y0+63}" letter-spacing="1" fill="{c}" style="font-size:11px">{e(p["tag"])}</text>
{desc}
<text x="{tx}" y="{y0+158}" class="dim" style="font-size:12px">{e(p["stack"])}</text>
{"".join(mets)}
{star}
<text x="{x0+cw-pad}" y="{y0+158}" text-anchor="end" class="dim" style="font-size:12px">{n}</text>
</g>'''
    text = p["name"] + p["tag"] + p["desc"] + p["stack"] + str(n) + "".join(a + b for a, b in p["metrics"])
    return slice_svg(CARD_H, body, title=p["name"],
                     desc=f'{p["name"]}: {p["desc"]} {", ".join(a + " " + b.lower() for a, b in p["metrics"])}. Built with {p["stack"].replace(" · ", ", ")}.', text=text)


def build_card(p, side, delay, stars=None):
    c = p.get('c', CYAN)
    p = dict(p, stars=stars.get(p["slug"], p["stars"]) if stars else p["stars"])
    x0 = 52 if side == "L" else 10          # card box, 378 wide, 20px gutter between the two cards
    cw, y0, ch = 378, 12, 176
    pad = 18
    tx = x0 + pad
    cut = 16
    box = f"M{x0} {y0}H{x0+cw-cut}L{x0+cw} {y0+cut}V{y0+ch}H{x0+cut}L{x0} {y0+ch-cut}Z"
    lines = textwrap.wrap(p["desc"], 43)
    assert len(lines) <= 3, lines
    tag_w = len(p["tag"]) * 7.6 + 16
    title_w = len(p["name"]) * 10.2
    desc = "\n".join(f'<text x="{tx}" y="{100 + i*20}" class="fg" style="font-size:13px">{e(l)}</text>' for i, l in enumerate(lines))
    sx = x0 + cw - pad
    star = f'<path transform="translate({sx - len(str(p["stars"]))*7.2 - 20} 158) scale(.55)" d="M10 0l2.9 6.6 7.1.6-5.4 4.7 1.6 7L10 15.2 3.8 18.9l1.6-7L0 7.2l7.1-.6z" fill="#e3b341"/>'
    body = f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<path d="{box}" fill="{c}" fill-opacity=".035"/>
<path d="{box}" fill="none" stroke="{c}" stroke-opacity=".4"/>
<path d="M{x0+cw-cut} {y0}L{x0+cw} {y0+cut}" stroke="{c}" stroke-width="2"/>
<text x="{tx}" y="{y0+34}" font-weight="700" fill="{c}" filter="url(#g)" opacity=".6" style="font-size:17px">{e(p["name"])}</text>
<text x="{tx}" y="{y0+34}" font-weight="700" fill="{c}" style="font-size:17px">{e(p["name"])}</text>
<path d="M{tx+title_w+11} {y0+31}l8-8M{tx+title_w+13} {y0+23}h6v6" fill="none" stroke="{c}" stroke-width="1.6"/>
<rect x="{tx}" y="{y0+46}" width="{tag_w}" height="18" fill="none" stroke="{p["tagc"]}" stroke-opacity=".8"/>
<text x="{tx+8}" y="{y0+59}" letter-spacing="1" fill="{p["tagc"]}" style="font-size:11px">{e(p["tag"])}</text>
{desc}
<text x="{tx}" y="{y0+158}" class="dim" style="font-size:12px">{e(p["stack"])}</text>
{star}
<text x="{sx}" y="{y0+158}" text-anchor="end" class="dim" style="font-size:12px">{p["stars"]}</text>
</g>'''
    text = p["name"] + p["tag"] + p["desc"] + p["stack"] + str(p["stars"])
    return half_slice(CARD_H, side, body, title=p["name"],
                      desc=f'{p["name"]}: {p["desc"]} Built with {p["stack"].replace(" · ", ", ")}. {p["stars"]} stars.', text=text)



# ─────────────────────────────── stats ────────────────────────────────


def fmt(n):
    return "—" if n is None else f"{n:,}"


def tile(x, y, w, h, label, value, sub, delay, pending=False, c=CYAN):
    vc = "#484f58" if pending else c
    glow = "" if pending else f'<text x="{x+16}" y="{y+50}" font-weight="700" fill="{c}" filter="url(#g)" opacity=".55" style="font-size:30px">{e(value)}</text>'
    return f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" fill-opacity=".035" stroke="{c}" stroke-opacity=".35"/>
<path d="M{x} {y+12}V{y}H{x+12}" fill="none" stroke="{c}" stroke-width="2"/>
<text x="{x+16}" y="{y+22}" letter-spacing="1.5" class="dim" style="font-size:10.5px">{e(label)}</text>
{glow}<text x="{x+16}" y="{y+50}" font-weight="700" fill="{vc}" style="font-size:30px">{e(value)}</text>
<text x="{x+16}" y="{y+h-12}" fill="#6e7681" style="font-size:12px">{e(sub)}</text>
</g>'''


def build_stats(d):
    y = datetime.date.fromisoformat(d["updated"])
    since = datetime.date.fromisoformat(d["created_at"][:10])
    yrs = (y - since).days // 365
    parts = []
    parts.append(heading(44, "stats", "// 03"))
    parts.append(f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> gh stats --user Yasaswini-ch</text></g>')
    # row 1 — big tiles
    tw, gap, ty, th = 182, 16, 118, 92
    t1 = [("TOTAL STARS", fmt(d["stars"]), f"across {d.get('repo_count', 'all')} repos" if d.get("repo_count") else "across all repos"),
          (f"CONTRIBUTIONS {d['year']}", fmt(d["contributions_year"]), f"{fmt(d['contributions_all'])} all time")
          if "contributions_year" in d else   # older data files only have commit counts
          (f"COMMITS {d['year']}", fmt(d["commits_year"]), f"{fmt(d['commits_all'])} all time"),
          ("PULL REQUESTS", fmt(d["prs"]), f"{fmt(d['prs_merged'])} merged"),
          ("CURRENT STREAK", f"{d['streak_current']}d", f"longest: {d['streak_longest']} days")]
    for i, (lab, val, sub) in enumerate(t1):
        parts.append(tile(X + i * (tw + gap), ty, tw, th, lab, val, sub, .25 + i * .08, c=(AMBER, CYAN, MAGENTA, GREEN)[i]))
    # row 2 — neofetch list + languages
    ry, rh = ty + th + 16, 150
    lw = 300
    kv = [("followers", fmt(d["followers"])), ("forks", fmt(d["forks"])),
          ("member since", f"{since:%b %Y} ({yrs}y)"), ("public repos", fmt(d.get("repo_count", 0)))]
    rows = "\n".join(
        f'<text x="{X+16}" y="{ry+38+i*28}" xml:space="preserve"><tspan class="cy">{e(k)}</tspan><tspan class="dim">{"." * (16 - len(k))}</tspan> <tspan class="fg">{e(v)}</tspan></text>'
        for i, (k, v) in enumerate(kv))
    parts.append(f'''<g class="ln" style="animation-delay:.6s">
<rect x="{X}" y="{ry}" width="{lw}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{X} {ry+12}V{ry}H{X+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
{rows}
</g>''')
    lx = X + lw + gap
    lwid = (FR - 36) - lx
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs)
    top = langs[:5]
    other = total - sum(v for _, v in top)
    items = [(k, v / total) for k, v in top] + ([("Other", other / total)] if other else [])
    cols = [CYAN, MAGENTA, GREEN, AMBER, VIOLET, "#6e7681"]
    bx, by, bw = lx + 16, ry + 42, lwid - 32
    segs, cx = [], bx
    for (k, p), c in zip(items, cols):
        w = bw * p
        segs.append(f'<rect x="{cx:.1f}" y="{by}" width="{max(w-2,1):.1f}" height="8" fill="{c}"/>')
        segs.append(f'<rect x="{cx:.1f}" y="{by}" width="{max(w-2,1):.1f}" height="8" fill="{c}" filter="url(#g)" opacity=".6"/>')
        cx += w
    legend = []
    for i, ((k, p), c) in enumerate(zip(items, cols)):
        col, row = i % 2, i // 2
        lxx = bx + col * (bw / 2)
        lyy = by + 36 + row * 26
        legend.append(f'<rect x="{lxx}" y="{lyy-9}" width="9" height="9" fill="{c}"/>'
                      f'<text x="{lxx+18}" y="{lyy}" class="fg" style="font-size:13px">{e(k)}</text>'
                      f'<text x="{lxx + bw/2 - 24}" y="{lyy}" text-anchor="end" class="dim" style="font-size:13px">{p*100:.1f}%</text>')
    parts.append(f'''<g class="ln" style="animation-delay:.7s">
<rect x="{lx}" y="{ry}" width="{lwid}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{lx} {ry+12}V{ry}H{lx+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
<text x="{lx+16}" y="{ry+24}" letter-spacing="1.5" class="dim" style="font-size:10.5px">TOP LANGUAGES</text>
<rect x="{bx}" y="{by}" width="{bw}" height="8" fill="#11161d"/>
{"".join(segs)}
{"".join(legend)}
</g>''')
    # row 3 — DEV Community (tiles without data are left out; the row hides if all are missing)
    dv = d.get("dev") or {}
    t3 = [(lab, dv.get(k)) for lab, k in (("ARTICLES", "articles"), ("REACTIONS", "reactions"), ("COMMENTS", "comments"),
                                          ("VIEWS", "views"), ("DEV FOLLOWERS", "followers"))]
    t3 = [(lab, v) for lab, v in t3 if v is not None]
    fy = ry + rh + 30
    if t3:
        dy = ry + rh + 34
        parts.append(f'<g class="ln" style="animation-delay:.8s"><text x="{X}" y="{dy}" class="dim"><tspan class="gr">$</tspan> dev stats --user Yasaswini-ch</text></g>')
        n = len(t3)
        dw = (FR - 36 - X - (n - 1) * 12) / n
        for i, (lab, val) in enumerate(t3):
            parts.append(tile(X + i * (dw + 12), dy + 16, dw, 76, lab, fmt(val), "", .9 + i * .06))
        fy = dy + 16 + 76 + 30
    parts.append(f'<text x="{FR-36}" y="{fy}" text-anchor="end" fill="#484f58" style="font-size:11px">// last sync {d["updated"]}</text>')
    h = up40(fy + 16)
    text = "".join(str(x) for x in ["~/stats// 03$ gh stats --user Yasaswini-ch dev stats", "".join(p for p in parts)])
    text = re.sub(r"<[^>]+>", "", text) + "0123456789,—%.★()d"
    activity = (f"{d['contributions_year']} contributions in {d['year']}, {d['contributions_all']} all time"
                if "contributions_year" in d else f"{d['commits_year']} commits in {d['year']}, {d['commits_all']} all time")
    desc = (f"GitHub stats: {d['stars']} total stars; {activity}; "
            f"{d['prs']} pull requests ({d['prs_merged']} merged); current streak {d['streak_current']} days, longest {d['streak_longest']}; "
            f"{d['followers']} followers; {d['forks']} forks; member since {since:%B %Y}; {d.get('repo_count', 0)} public repos. "
            "Top languages: " + ", ".join(f"{k} {p*100:.1f}%" for k, p in items) + "."
            + ("" if not t3 else " DEV Community: " + ", ".join(f"{fmt(v)} {lab.lower()}" for lab, v in t3) + "."))
    return slice_svg(h, "\n".join(parts), title="Stats", desc=desc, text=html.unescape(text))





# ───────────────────────────── about / now building ─────────────────────────────
ABOUT = [
    ("name", "Yasaswini Chebolu"),
    ("role", "AI/ML engineer · open-source contributor"),
    ("education", "B.Tech CS & ML @ GVPCEW"),
    ("location", "Andhra Pradesh, India"),
    ("focus", "ML for health, climate and privacy"),
    ("open to", "collaborations · research · mentoring"),
]
NOW_OVERRIDE = None     # e.g. ("mol2pat", "molecule to concentration-time curve"); None = latest pushed repo


def build_about(articles):
    parts = [heading(44, "about", "// 02", MAGENTA),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> whoami --verbose</text></g>']
    bw = FR - 36 - X
    by, bh = 118, 20 + len(ABOUT) * 28
    rows = "\n".join(
        f'<text x="{X+16}" y="{by+34+i*28}" xml:space="preserve"><tspan fill="{MAGENTA}">{e(k)}</tspan><tspan class="dim">{"." * (14 - len(k))}</tspan> <tspan class="fg">{e(v)}</tspan></text>'
        for i, (k, v) in enumerate(ABOUT))
    parts.append(f'''<g class="ln" style="animation-delay:.3s">
<rect x="{X}" y="{by}" width="{bw}" height="{by and bh}" fill="{MAGENTA}" fill-opacity=".04" stroke="{MAGENTA}" stroke-opacity=".4"/>
<path d="M{X} {by+12}V{by}H{X+12}" fill="none" stroke="{MAGENTA}" stroke-width="2"/>
{rows}
</g>''')
    # now building: the most recently pushed repo, unless overridden
    if NOW_OVERRIDE:
        name, what = NOW_OVERRIDE
    else:
        a = articles[0] if articles else {"title": "something new", "published_at": ""}
        name, _, what = a["title"].partition(" — ")
    what = (what[:58].rsplit(" ", 1)[0] + "…") if len(what) > 58 else what
    ny = by + bh + 22
    parts.append(f'''<g class="ln" style="animation-delay:.6s">
<rect x="{X}" y="{ny}" width="{bw}" height="44" fill="{GREEN}" fill-opacity=".06" stroke="{GREEN}" stroke-opacity=".5"/>
<circle class="dot" cx="{X+20}" cy="{ny+22}" r="4" fill="{GREEN}"/>
<text x="{X+38}" y="{ny+26}" letter-spacing="1.5" fill="{GREEN}" style="font-size:11px">NOW BUILDING</text>
<text x="{X+164}" y="{ny+27}" font-weight="700" fill="#f0fbff" style="font-size:14px">{e(name)}</text>
<text x="{X+164+len(name)*8.4+12}" y="{ny+27}" class="dim" style="font-size:13px">{e(what)}</text>
</g>''')
    h = up40(ny + 44 + 26)
    text = ("~/about// 02$ whoami --verbose" + "".join(k + v for k, v in ABOUT) + "NOW BUILDING" + name + what + "…")
    desc = "About: " + "; ".join(f"{k} {v}" for k, v in ABOUT) + f". Now building {name}."
    return slice_svg(h, "\n".join(parts), title="About", desc=desc, text=text)


# ───────────────────────────── hackathon timeline ─────────────────────────────
HACKS = [
    ("2026-11", "Code for a Billion · Waste Management", "Kachra Satya", GREEN),
    ("2026-11", "NASA Space Apps Challenge 2026", "Fire Harmonize", AMBER),
    ("2026-10", "Global Hack Week", "umbrella-checker", CYAN),
    ("2026-09", "iQOO City Battles 2026", "bill-compliance-scanner", MAGENTA),
    ("2026-09", "Women Who Master × Logitech", "Zonal #7 · Finalist", MAGENTA),
    ("2026-07", "NSRI Summer Research Hackathon 2026", "Health track · research", PURPLE),
    ("2025-11", "Vibeathon '25", "MindMap.AI", VIOLET),
    ("2025-10", "NASA Space Apps Challenge 2025", "Reykjanes SAR", VIOLET),
]


def build_hackathons():
    parts = [heading(44, "hackathons", "// 06", AMBER),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git log --all --grep=hackathon</text></g>']
    y0, rh = 124, 36
    lx = X + 5
    parts.append(f'<line x1="{lx}" y1="{y0}" x2="{lx}" y2="{y0 + (len(HACKS)-1)*rh + 4}" stroke="{AMBER}" stroke-opacity=".35"/>')
    for i, (d, ev, proj, c) in enumerate(HACKS):
        y = y0 + i * rh
        parts.append(f'''<g class="ln" style="animation-delay:{.25 + i*.09:.2f}s">
<circle cx="{lx}" cy="{y+2}" r="4.5" fill="#03040a" stroke="{c}" stroke-width="2"/>
<circle cx="{lx}" cy="{y+2}" r="2" fill="{c}"/>
<text x="{X+26}" y="{y+7}" class="dim" style="font-size:13px">{d}</text>
<text x="{X+98}" y="{y+7}" class="fg" style="font-size:14px">{e(ev)}</text>
<text x="{FR-36}" y="{y+7}" text-anchor="end" font-weight="700" fill="{c}" style="font-size:13px">{e(proj)}</text>
</g>''')
    h = up40(y0 + len(HACKS) * rh + 20)
    text = "~/hackathons// 06$ git log --all --grep=hackathon" + "".join(d + ev + pr for d, ev, pr, _ in HACKS)
    desc = "Hackathon timeline: " + "; ".join(f"{d} {ev} with {pr}" for d, ev, pr, _ in HACKS) + "."
    return slice_svg(h, "\n".join(parts), title="Hackathons", desc=desc, text=text)


# ───────────────────────── achievements / open source / learning ─────────────────────────
ACHIEVEMENTS = [
    ("NSRI SUMMER RESEARCH HACKATHON", "Top 5 Health Track · #26 of 100 Finalists", GREEN),
    ("WOMEN WHO MASTER × LOGITECH", "Vizag Zonal Rank #7 · Grand Finalist", MAGENTA),
    ("NASA SPACE APPS CHALLENGE", "Global Finalist · Top 105", AMBER),
    ("HARVARD ALP", "Accelerated Leadership Program", MAGENTA),
    ("MCKINSEY FORWARD", "Strategic development program", CYAN),
    ("GDG ON-CAMPUS GVPCEW", "ML Lead", GREEN),
    ("GDG SOLUTIONS", "Global Nominee", VIOLET),
    ("OPEN SOURCE CONNECT INDIA", "NexFellow", AMBER),
]
OPENSOURCE = [
    ("STUDENTS MENTORED", "100+", "open-source workshops", AMBER),
    ("MERGED PRS", "5+", "production repos", MAGENTA),
    ("CAMPUS AMBASSADOR", "GSSoC", "2025 edition", GREEN),
    ("OPEN SOURCE CONNECT", "OSCI", "India 2025 fellow", CYAN),
]
LEARNING = [
    ("building", GREEN, ["Advanced RAG architectures", "Vector databases & embeddings", "Multi-modal AI systems"]),
    ("exploring", VIOLET, ["MLOps & model deployment", "Edge AI & optimization", "Platform engineering"]),
]


def wide_tile(x, y, w, h, label, title, sub, delay, c):
    return f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" fill-opacity=".05" stroke="{c}" stroke-opacity=".4"/>
<path d="M{x} {y+12}V{y}H{x+12}" fill="none" stroke="{c}" stroke-width="2"/>
<text x="{x+16}" y="{y+22}" letter-spacing="1.5" class="dim" style="font-size:10.5px">{e(label)}</text>
<text x="{x+16}" y="{y+46}" font-weight="700" fill="{c}" style="font-size:16px">{e(title)}</text>
{f'<text x="{x+16}" y="{y+h-12}" fill="#6e7681" style="font-size:12px">{e(sub)}</text>' if sub else ""}
</g>'''


def build_achievements():
    parts = [heading(44, "achievements", "// 07", AMBER),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> cat ~/achievements.log</text></g>']
    cw, gap, y, th = (FR - 36 - X - 16) / 2, 16, 118, 80
    for i, (lab, sub, c) in enumerate(ACHIEVEMENTS):
        col, row = i % 2, i // 2
        parts.append(wide_tile(X + col * (cw + gap), y + row * (th + 14), cw, th, f"0{i+1}", lab, sub, .25 + i * .08, c))
    rows = (len(ACHIEVEMENTS) + 1) // 2
    h = up40(y + rows * (th + 14) + 10)
    text = "~/achievements// 07$ cat ~/achievements.log" + "".join(a + b for a, b, _ in ACHIEVEMENTS)
    desc = "Achievements and leadership: " + "; ".join(f"{a.title()}, {b}" for a, b, _ in ACHIEVEMENTS) + "."
    return slice_svg(h, "\n".join(parts), title="Achievements", desc=desc, text=text)


def build_opensource():
    parts = [heading(44, "open-source", "// 08", GREEN),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git shortlog --community</text></g>']
    tw, gap, ty, th = 182, 16, 118, 92
    for i, (lab, val, sub, c) in enumerate(OPENSOURCE):
        parts.append(tile(X + i * (tw + gap), ty, tw, th, lab, val, sub, .25 + i * .08, c=c))
    h = up40(ty + th + 24)
    text = "~/open-source// 08$ git shortlog --community" + "".join(a + b + c for a, b, c, _ in OPENSOURCE)
    desc = "Open source: " + "; ".join(f"{b} {a.lower()} ({c})" for a, b, c, _ in OPENSOURCE) + "."
    return slice_svg(h, "\n".join(parts), title="Open source", desc=desc, text=text)


def build_learning():
    parts = [heading(44, "learning", "// 09", VIOLET),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git diff --stat skills</text></g>']
    cw, gap, y, th = (FR - 36 - X - 16) / 2, 16, 118, 124
    for i, (lab, c, items) in enumerate(LEARNING):
        x = X + i * (cw + gap)
        lines = "".join(f'<text x="{x+16}" y="{y+52+k*26}" style="font-size:14px"><tspan fill="{c}" font-weight="700">+</tspan><tspan class="fg"> {e(t)}</tspan></text>' for k, t in enumerate(items))
        parts.append(f'''<g class="ln" style="animation-delay:{.25 + i*.1:.2f}s">
<rect x="{x}" y="{y}" width="{cw}" height="{th}" fill="{c}" fill-opacity=".05" stroke="{c}" stroke-opacity=".4"/>
<path d="M{x} {y+12}V{y}H{x+12}" fill="none" stroke="{c}" stroke-width="2"/>
<text x="{x+16}" y="{y+24}" letter-spacing="1.5" class="dim" style="font-size:10.5px">{e(lab.upper())}</text>
{lines}
</g>''')
    h = up40(y + th + 24)
    flat = [t for _, _, ts in LEARNING for t in ts]
    text = "~/learning// 09$ git diff --stat skills" + "".join(lab.upper() for lab, _, _ in LEARNING) + "".join(flat) + "+"
    desc = "Currently learning: " + "; ".join(flat) + "."
    return slice_svg(h, "\n".join(parts), title="Currently learning", desc=desc, text=text)


# ───────────────────────────────── whale ──────────────────────────────────
GIF = pathlib.Path(os.environ.get("TULKUN_GIF") or ROOT / "tulkun" / "tulkun.gif")


def purple_gif(path):
    """Re-tints the whale to one purple hue (shading, outline and transparency are kept), so the whale
    matches the page instead of the colours of the languages it was generated from."""
    try:
        from PIL import Image, ImageSequence
    except ImportError:             # no Pillow: use the whale as generated
        return path.read_bytes()
    src = Image.open(path)
    frames, durations = [], []
    for fr in ImageSequence.Iterator(src):
        rgba = fr.convert("RGBA")
        alpha = rgba.getchannel("A")
        h, sat, v = rgba.convert("RGB").convert("HSV").split()
        h = h.point(lambda _: 190)                                   # ~268 degrees: purple
        sat = sat.point(lambda x: min(255, int(x * 0.9 + 50)))       # keep the whites light, never grey
        out = Image.merge("HSV", (h, sat, v)).convert("RGB").convert("RGBA")
        out.putalpha(alpha)
        frames.append(out)
        durations.append(fr.info.get("duration", src.info.get("duration", 66)))
    buf = io.BytesIO()
    frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=durations,
                   loop=0, disposal=2)
    return buf.getvalue()


# seven faint stars behind the whale — easy to miss on purpose
STARS = [(40, 30, 1.6, 0.0), (130, 70, 1.2, 1.1), (255, 20, 1.8, 2.3), (390, 55, 1.2, 0.6),
         (505, 25, 1.6, 1.7), (585, 80, 1.2, 2.9), (610, 18, 1.4, 0.3)]


def build_whale(gif):
    """A pixel-art whale (git-tulkun) that grows with the year's contributions, embedded as a data URI
    so it can sit inside the console frame (external images are blocked inside an SVG)."""
    gw, gh = 640, 280
    gx, gy = (W - gw) // 2, 120
    b64 = base64.b64encode(purple_gif(gif)).decode() if gif else ""
    img = (f'<image x="{gx}" y="{gy}" width="{gw}" height="{gh}" style="image-rendering:pixelated" href="data:image/gif;base64,{b64}"/>'
           if gif else
           f'<text x="{W/2}" y="{gy+gh/2}" text-anchor="middle" class="dim">// the whale hatches after the first workflow run</text>')
    stars = "".join(f'<circle class="tw" style="animation-delay:{d}s" cx="{gx+x}" cy="{gy+y}" r="{r}" fill="#e9defc"/>' for x, y, r, d in STARS)
    frame = (f'<path d="M{gx-8} {gy+16}V{gy-8}H{gx+16}M{gx+gw-16} {gy-8}H{gx+gw+8}V{gy+16}M{gx+gw+8} {gy+gh-16}V{gy+gh+8}H{gx+gw-16}M{gx+16} {gy+gh+8}H{gx-8}V{gy+gh-16}" '
             f'fill="none" stroke="{PURPLE}" stroke-width="2"/>')
    parts = [heading(44, "whale", "// 10", PURPLE),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git-tulkun --login {USER_NAME} <tspan fill="#484f58"># grows with your contributions, resets every Jan 1</tspan></text></g>',
             f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="#0b0714"/>',
             f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="url(#aura)"/>', stars, img, frame]
    h = up40(gy + gh + 30)
    text = f"~/whale// 10$ git-tulkun --login {USER_NAME} # grows with your contributions, resets every Jan 1// the whale hatches after the first workflow run"
    css = "@keyframes tw{0%,100%{opacity:.15}50%{opacity:.7}}.tw{animation:tw 4.5s ease-in-out infinite}"
    defs = f'<radialGradient id="aura" cx=".5" cy=".55" r=".6"><stop offset="0" stop-color="{PURPLE}" stop-opacity=".22"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>'
    return slice_svg(h, "\n".join(parts), title="Contribution whale",
                     desc="A pixel-art whale that grows with the year's GitHub contributions.", text=text, css=css, defs=defs)


# ─────────────────────────────── stack ────────────────────────────────
STACK = [
    ("languages", ["Python", "C++", "SQL", "TypeScript", "JavaScript"]),
    ("ml / dl", ["PyTorch", "TensorFlow", "scikit-learn"]),
    ("llm / rag", ["LangChain", "FAISS", "Hugging Face", "OpenAI"]),
    ("infra", ["Docker", "Azure", "Streamlit", "FastAPI"]),
]


def build_stack():
    parts = [heading(44, "stack", "// 11", VIOLET),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> scan --loadout --top-level</text></g>']
    y, rowh = 126, 44
    cw = 0.6 * 13          # char advance at 13px
    for r, (cat, items) in enumerate(STACK):
        c = (CYAN, MAGENTA, GREEN, AMBER, VIOLET)[r % 5]
        parts.append(f'<g class="ln" style="animation-delay:{.25 + r*.1:.2f}s">')
        parts.append(f'<text x="{X}" y="{y+20}" class="dim" style="font-size:13px">{e(cat)}</text>')
        parts.append(f'<text x="{X+104}" y="{y+20}" fill="{c}" style="font-size:13px">›</text>')
        x = X + 124
        for it in items:
            w = len(it) * cw + 26
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="30" fill="{c}" fill-opacity=".06" stroke="{c}" stroke-opacity=".55"/>')
            parts.append(f'<path d="M{x:.1f} {y+8}V{y}H{x+8:.1f}" fill="none" stroke="{c}" stroke-width="2"/>')
            parts.append(f'<text x="{x+13:.1f}" y="{y+20}" font-weight="700" fill="{c}" style="font-size:13px">{e(it)}</text>')
            x += w + 10
        parts.append("</g>")
        y += rowh
    h = up40(y + 10)
    text = "~/stack// 11$ scan --loadout --top-level›" + "".join(c + "".join(i) for c, i in STACK)
    desc = "Tech stack. " + " ".join(f"{c}: {', '.join(i)}." for c, i in STACK)
    return slice_svg(h, "\n".join(parts), title="Tech stack", desc=desc, text=text)


# ─────────────────────────────── writing ──────────────────────────────
HEART = "M8 14.2 6.9 13.2C3 9.7.5 7.4.5 4.6.5 2.3 2.3.5 4.6.5c1.3 0 2.5.6 3.4 1.6C8.9 1.1 10.1.5 11.4.5c2.3 0 4.1 1.8 4.1 4.1 0 2.8-2.5 5.1-6.4 8.6z"
BUBBLE = "M1.5 1.5h13v9h-7l-3.5 3v-3h-2.5z"


def build_writing_head():
    body = heading(44, "recent", "// 12", GREEN) + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git log --repos -n 5 <tspan fill="#484f58"># auto-updated</tspan></text></g>'''
    return slice_svg(120, body, title="Writing", desc="Recently updated repositories",
                     text="~/recent// 12$ git log --repos -n 5 # auto-updated")


def build_article_row(a, i):
    date = a["published_at"][:10]
    title = a["title"]
    maxc = 58
    shown = title if len(title) <= maxc else title[:maxc - 1].rstrip(" .,:;") + "…"
    tx = X + 112
    rx = FR - 36
    rc, cc = str(a["reactions"]), str(a["comments"])
    # right block:  ♥ 169   ▭ 218   ↗
    ax = rx - 10
    cx_num = ax - 18
    cx_icon = cx_num - 3 * 7.8 - 22       # fixed columns (room for 3 digits) so rows line up
    rx_num = cx_icon - 16
    rx_icon = rx_num - 3 * 7.8 - 22
    rx_num, rx_icon = cx_num, cx_icon
    body = f'''<g class="ln" style="animation-delay:{.2 + i*.08:.2f}s">
<rect x="{X-10}" y="4" width="{rx - X + 20}" height="32" fill="{CYAN}" fill-opacity="{'.04' if i % 2 == 0 else '0'}"/>
<text x="{X}" y="25" class="dim" style="font-size:13px">{date}</text>
<text x="{X+94}" y="25" class="cy" style="font-size:13px">›</text>
<text x="{tx}" y="25" class="fg" style="font-size:14px">{e(shown)}</text>
<path transform="translate({rx_icon:.1f} 13) scale(.8)" d="{HEART}" fill="{MAGENTA}"/>
<text x="{rx_num:.1f}" y="25" text-anchor="end" class="dim" style="font-size:13px">{rc}</text>
<path d="M{ax-6} 25l8-8M{ax-4} 17h6v6" fill="none" stroke="{CYAN}" stroke-width="1.5"/>
</g>'''
    text = date + "›" + shown + rc + cc
    return slice_svg(40, body, title=title,
                     desc=f"{title}. Updated {date}. {rc} stars.", text=text)


def build_verify_link(label=" verify the NSRI 2026 result on nsri-hackathon.org", title="Verify the NSRI result",
                      desc="Official NSRI Summer Research Hackathon 2026 results page"):
    ax = X + 14 + len(label) * 7.8 + 8
    body = f'''<g class="ln" style="animation-delay:.3s">
<text x="{X}" y="26" style="font-size:13px"><tspan class="gr">&gt;&gt;</tspan><tspan fill="{GREEN}">{e(label)}</tspan></text>
<path d="M{ax} 26l8-8M{ax+2} 18h6v6" fill="none" stroke="{GREEN}" stroke-width="1.5"/>
</g>'''
    return slice_svg(40, body, title=title, desc=desc, text=">>" + label)


def build_writing_more():
    body = f'''<g class="ln" style="animation-delay:.7s">
<text x="{X}" y="26" style="font-size:13px"><tspan class="gr">&gt;&gt;</tspan><tspan class="cy"> browse all repositories</tspan></text>
<path d="M{X+228} 26l8-8M{X+230} 18h6v6" fill="none" stroke="{CYAN}" stroke-width="1.5"/>
</g>'''
    return slice_svg(40, body, title="All repositories", desc="Browse all repositories",
                     text=">> browse all repositories")


# ──────────────────────────────── links ───────────────────────────────
LINKS = [
    ("portfolio", "Portfolio", "my work", "https://portofolio-beta-eosin.vercel.app/"),
    ("linkedin", "LinkedIn", "connect", "https://linkedin.com/in/yasaswini-chebolu"),
    ("medium", "Medium", "my writing", "https://medium.com/@yasaswinichebolu94"),
    ("mail", "Email", "say hello", "mailto:cheboluyasaswini@gmail.com"),
    ("github", "GitHub", "@Yasaswini-ch", "https://github.com/Yasaswini-ch?tab=repositories"),
]
GLYPHS = {"linkedin": "in", "portfolio": "P", "medium": "M", "mail": "@", "github": "gh"}
ICONS = json.load(open(HERE / "icons.json", encoding="utf-8"))
SEG = W // len(LINKS)     # 176 px per button slice
BTN_W, BTN_GAP = 124, 39  # buttons line up with the text column (x = 52 … 828)


def icon_markup(key, x, y, size=18):
    if key in GLYPHS:   # simple generic glyph badge
        return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{CYAN}"/>'
                f'<text x="{x + size/2}" y="{y + size - 4.5}" text-anchor="middle" font-weight="700" fill="#03040a" style="font-size:11px">{GLYPHS[key]}</text>')
    d = ICONS[key]
    return f'<path transform="translate({x} {y}) scale({size/24})" d="{d}" fill="{CYAN}"/>'


def build_links_head():
    body = heading(44, "links", "// 01") + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ping Yasaswini-ch --all-channels</text></g>'''
    return slice_svg(120, body, title="Links", desc="Where to find me", text="~/links// 01$ ping Yasaswini-ch --all-channels")


def build_link_button(k):
    key, label, handle, url = LINKS[k]
    h = 80
    x0 = SEG * k                       # this slice's position inside the full-width row
    lx = X + k * (BTN_W + BTN_GAP) - x0
    first, last = k == 0, k == len(LINKS) - 1
    bg0 = FL - x0 if first else 0
    bg1 = FR - x0 if last else SEG
    rails = (f"M{FL - x0} 0V{h}" if first else "") + (f"M{FR - x0} 0V{h}" if last else "")
    glow = (f"M{FL - x0} -40V{h+40}" if first else "") + (f"M{FR - x0} -40V{h+40}" if last else "")
    by, bh, cut = 12, 56, 12
    box = f"M{lx} {by}H{lx+BTN_W-cut}L{lx+BTN_W} {by+cut}V{by+bh}H{lx}Z"
    text = label + handle + "inPMgh@"
    body = f'''<g class="ln" style="animation-delay:{.25 + k*.08:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".05"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".55"/>
<path d="M{lx+BTN_W-cut} {by}L{lx+BTN_W} {by+cut}" stroke="{CYAN}" stroke-width="2"/>
<g filter="url(#g)" opacity=".5">{icon_markup(key, lx+12, by+11)}</g>
{icon_markup(key, lx+12, by+11)}
<text x="{lx+38}" y="{by+25}" font-weight="700" class="cy" style="font-size:13px">{e(label)}</text>
<text x="{lx+12}" y="{by+46}" class="dim" style="font-size:10px">{e(handle)}</text>
</g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{SEG}" height="{h}" viewBox="0 0 {SEG} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(label)}</title>
<desc id="d">{e(label)}: {e(url)}</desc>
<style>
{faces(text + visible(body))}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<pattern id="grid" x="{(-x0) % 40}" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>
</defs>
{f'<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>' if glow else ""}
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="#03040a"/>
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="url(#grid)"/>
{body}
{f'<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>' if rails else ""}
</svg>
'''

# ─────────────────────────── contribution city ────────────────────────

CITY_TW, CITY_TH = 25, 12.5                  # iso tile width / height
CITY_OX, CITY_OY = 152.5, 262                # grid origin inside the 880-wide slice
CITY_HMAX = 118                              # tallest building, px
ROOFS = ["#0c2d6b", "#1554c0", "#2f81f7", "#1fd5ff"]   # navy → electric blue, matching the neon console
WIN_ON, WIN_ON_SIDE, WIN_OFF = "#7df9ff", "#4cc9f0", "#111827"


def _shade(hexc, f):
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))


def _p(x, y):
    return f"{x:.1f},{y:.1f}"


def _rng(seed):
    """Tiny deterministic PRNG, so the same data always draws the same windows."""
    state = int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16)
    while True:
        state = (state * 6364136223846793005 + 1442695040888963407) % 2**64
        yield (state >> 11) / 2**53


def _levels(counts):
    """GitHub-style quartile thresholds over the non-zero days."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return [1, 1, 1]
    q = lambda f: nz[min(len(nz) - 1, int(len(nz) * f))]
    return [q(.25), q(.5), q(.75)]


def build_city(calendar, updated):
    days = [(datetime.date.fromisoformat(d), n) for d, n in calendar]
    counts = [n for _, n in days]
    total, peak = sum(counts), max(counts) if counts else 0
    lv = _levels(counts)
    rnd = _rng(f"{updated}-{total}")
    start = days[0][0]

    cells = []
    for d, n in days:
        idx = (d - start).days
        cells.append((idx // 7, (d.weekday() + 1) % 7, n))      # week column, Sunday = 0
    cells.sort(key=lambda c: (c[0] + c[1], c[0]))                 # back to front

    shapes, flick = [], 0
    for w, dow, n in cells:
        cx = CITY_OX + (w - dow) * CITY_TW / 2
        cy = CITY_OY + (w + dow) * CITY_TH / 2
        L, R = (cx - CITY_TW / 2, cy), (cx + CITY_TW / 2, cy)
        T, B = (cx, cy - CITY_TH / 2), (cx, cy + CITY_TH / 2)
        if n == 0:
            shapes.append(f'<path d="M{_p(*T)}L{_p(*R)}L{_p(*B)}L{_p(*L)}Z" fill="#161b22" stroke="#0d1117" stroke-width=".6"/>')
            continue
        h = 8 + (CITY_HMAX - 8) * math.sqrt(n / peak)
        level = sum(n > t for t in lv)
        Tu, Ru, Bu, Lu = [(x, y - h) for x, y in (T, R, B, L)]
        shapes.append(f'<path d="M{_p(*L)}L{_p(*B)}L{_p(*Bu)}L{_p(*Lu)}Z" fill="#1a2440"/>'
                      f'<path d="M{_p(*B)}L{_p(*R)}L{_p(*Ru)}L{_p(*Bu)}Z" fill="#111831"/>'
                      f'<path d="M{_p(*Tu)}L{_p(*Ru)}L{_p(*Bu)}L{_p(*Lu)}Z" fill="{ROOFS[level]}"/>')
        on, side, off, fl = [], [], [], []
        for face, (a, b) in (("l", (L, B)), ("r", (B, R))):
            for r in range(int((h - 6) // 7)):
                v0 = 5 + r * 7
                for u0 in (.18, .58):
                    lit = next(rnd) < .55
                    if not lit and next(rnd) < .5:
                        continue
                    pts = [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - v)
                           for u, v in ((u0, v0), (u0 + .26, v0), (u0 + .26, v0 + 3.2), (u0, v0 + 3.2))]
                    seg = "M" + "L".join(_p(*q) for q in pts) + "Z"
                    if not lit:
                        off.append(seg)
                    elif next(rnd) < .03:
                        fl.append((seg, face))
                    else:
                        (on if face == "l" else side).append(seg)
        if off:
            shapes.append(f'<path d="{"".join(off)}" fill="{WIN_OFF}"/>')
        if on:
            shapes.append(f'<path d="{"".join(on)}" fill="{WIN_ON}"/>')
        if side:
            shapes.append(f'<path d="{"".join(side)}" fill="{WIN_ON_SIDE}"/>')
        for seg, face in fl:
            flick += 1
            shapes.append(f'<path class="f{flick % 3}" d="{seg}" fill="{WIN_ON if face == "l" else WIN_ON_SIDE}"/>')

    # night sky in the empty top-right corner: stars, moon, a plane crossing
    stars = []
    for i in range(46):
        x, y = 470 + next(rnd) * 350, 118 + next(rnd) * 150
        if x > 700 and y < 215:           # keep the moon clear
            continue
        cls = f' class="s{i % 3}"' if i % 3 == 0 else ""
        stars.append(f'<circle{cls} cx="{x:.1f}" cy="{y:.1f}" r="{(.6, .8, 1.1)[i % 3]}" fill="#c9d1d9" opacity="{.35 + next(rnd) * .5:.2f}"/>')
    busiest_d, busiest_n = max(days, key=lambda t: t[1]) if days else (None, 0)
    info = [f'<tspan class="cy" font-weight="700">{total:,}</tspan> contributions · last 365 days',
            f'busiest day <tspan class="fg">{busiest_d:%b} {busiest_d.day}</tspan> · {busiest_n}' if busiest_n else "",
            f'{sum(1 for n in counts if n)} active days']
    info_svg = "".join(f'<text x="{FR-36}" y="{300 + i*20}" text-anchor="end" class="dim" style="font-size:12px">{t}</text>'
                       for i, t in enumerate(info) if t)
    legend = "".join(f'<rect x="{X + 52 + i*16}" y="{642}" width="11" height="11" fill="{c}"/>'
                     for i, c in enumerate(["#161b22"] + ROOFS))
    body = heading(44, "contribution-city", "// 04", GREEN) + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> render-city --last 365d <tspan fill="#484f58"># one building per day</tspan></text></g>
<g>{"".join(stars)}</g>
<circle cx="{FR-80}" cy="{160}" r="40" fill="url(#moonglow)"/>
<circle cx="{FR-80}" cy="{160}" r="14" fill="#e6edf3"/>
<circle cx="{FR-74}" cy="{155}" r="12.5" fill="#03040a"/>
<g class="plane"><g transform="translate(0 132)"><rect x="0" y="0" width="14" height="2" rx="1" fill="#484f58"/><circle class="bl" cx="0" cy="1" r="1.6" fill="#ff7b72"/><circle class="bl" cx="14" cy="1" r="1.6" fill="#f0f6fc" style="animation-delay:.7s"/></g></g>
{info_svg}
{"".join(shapes)}
<text x="{X}" y="{652}" class="dim" style="font-size:11px">quiet</text>{legend}<text x="{X + 52 + 5*16 + 6}" y="{652}" class="dim" style="font-size:11px">skyscraper</text>'''
    css = f"""@keyframes tw{{0%,100%{{opacity:.9}}50%{{opacity:.15}}}}
@keyframes fl{{0%,40%,100%{{opacity:1}}45%,60%{{opacity:.1}}}}
@keyframes blink{{0%,90%,100%{{opacity:0}}93%{{opacity:1}}}}
@keyframes fly{{from{{transform:translate({FL - 40}px,0)}}to{{transform:translate({FR + 40}px,-30px)}}}}
.s0{{animation:tw 3s infinite}}
.f0{{animation:fl 5s infinite}}.f1{{animation:fl 7s infinite 2s}}.f2{{animation:fl 9s infinite 4s}}
.plane{{animation:fly 26s linear infinite}}.bl{{animation:blink 1.4s infinite}}"""
    defs = f'<radialGradient id="moonglow"><stop offset="0" stop-color="#f0f6fc" stop-opacity=".22"/><stop offset="1" stop-color="#f0f6fc" stop-opacity="0"/></radialGradient>'
    desc = (f"Contribution city: an isometric night skyline with one building per day of the last year, "
            f"taller and brighter for busier days. {total:,} contributions"
            + (f", busiest day {busiest_d:%B} {busiest_d.day} with {busiest_n}" if busiest_n else "") + ".")
    return slice_svg(680, body, title="Contribution city", desc=desc,
                     text="~/contribution-city// 04$ render-city --last 365d # one building per dayquietskyscraper",
                     css=css, defs=defs)


def write(rel, svg):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main():
    global OUT
    import argparse
    ap = argparse.ArgumentParser(description="Render the profile SVGs from data/*.json.")
    ap.add_argument("--data", type=pathlib.Path, default=DATA, help="folder with stats.json and articles.json")
    ap.add_argument("--out", type=pathlib.Path, default=OUT, help="folder to write the SVGs into")
    args = ap.parse_args()
    OUT = args.out
    stats = json.load(open(args.data / "stats.json", encoding="utf-8"))
    articles = json.load(open(args.data / "articles.json", encoding="utf-8"))
    stars = stats.get("repo_stars", {})
    write("header.svg", build_header())
    write("links.svg", build_links_head())
    for k, (key, *_) in enumerate(LINKS):
        write(f"links/{key}.svg", build_link_button(k))
    write("about.svg", build_about(articles))
    write("stats.svg", build_stats(stats))
    if (args.data / "calendar.json").exists():
        write("contribution-city.svg", build_city(json.load(open(args.data / "calendar.json", encoding="utf-8")), stats["updated"]))
    write("projects.svg", build_projects_head())
    small = [p for p in PROJECTS if not p.get("featured")]
    for p in PROJECTS:
        if p.get("featured"):
            write(f"card-{p.get('file', p['slug'])}.svg", build_feature_card(p, stars))
    for i, p in enumerate(small):
        write(f"card-{p['slug']}.svg", build_card(p, "L" if i % 2 == 0 else "R", 0.3 + i * 0.12, stars))
    write("hackathons.svg", build_hackathons())
    write("achievements.svg", build_achievements())
    write("nsri-link.svg", build_verify_link())
    write("wwm-link.svg", build_verify_link(" verify the zonal ranking on aspireforher.com", "Verify the Women Who Master ranking",
                                            "Official Women Who Master 2026 zonal winners page"))
    write("open-source.svg", build_opensource())
    write("learning.svg", build_learning())
    if GIF.exists():
        write("whale.svg", build_whale(GIF))
    elif not (OUT / "whale.svg").exists():
        write("whale.svg", build_whale(None))
    write("stack.svg", build_stack())
    write("writing.svg", build_writing_head())
    for i, a in enumerate(articles[:5]):
        write(f"writing/post-{i+1}.svg", build_article_row(a, i))
    write("writing/all-articles.svg", build_writing_more())
    write("footer.svg", build_footer())
    print("rendered", len(list(OUT.rglob("*.svg"))), "SVGs into", OUT)


if __name__ == "__main__":
    main()
