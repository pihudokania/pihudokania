#!/usr/bin/env python3
"""Builds README.md and every SVG in assets/ from profile.json. Standard library only.
Inside GitHub Actions the activity panel is drawn from live GitHub data."""
import datetime as dt, html, json, os, re, textwrap, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
P = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
ICONS = "https://cdn.jsdelivr.net/npm/simple-icons@16.41.0/icons/{}.svg"
DATA = "https://cdn.jsdelivr.net/npm/simple-icons@16.41.0/data/simple-icons.json"

T = dict(paper="#101114", panel="#191B20", ink="#F2F0EC", mute="#92949C", rule="#303139",
         accent="#A99BCB", heat=["#24262D", "#3B3850", "#5A5377", "#7E729E", "#A99BCB"])
SERIF = "'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif"
SANS = "'Helvetica Neue',Helvetica,Arial,sans-serif"
SECTIONS = [("About", "About"), ("Selected Projects", "Projects"), ("Technology Index", "Index"),
            ("Currently Exploring", "Exploring"), ("GitHub Activity", "Activity"), ("Contact", "Contact")]
e = lambda s: html.escape(str(s), quote=True)

def text(x, y, s, size, fill, font=SANS, spacing=0, anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'letter-spacing="{spacing}" text-anchor="{anchor}"{st}>{e(s)}</text>')

def line(x1, y1, x2, y2, c=None, w=1):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c or T["rule"]}" stroke-width="{w}"/>'

def svg(w, h, body, label, bg=None, border=True):
    back = f'<rect width="{w}" height="{h}" fill="{bg or T["paper"]}"/>'
    if border:
        back += f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="3" fill="none" stroke="{T["rule"]}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{int(h)}" viewBox="0 0 {w} {int(h)}" '
            f'role="img" aria-label="{e(label)}">{back}{body}</svg>\n')

def write(name, content):
    (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8")

def pic(name, alt, mobile=False, width="100%"):
    img = f'<img src="assets/{name}.svg" alt="{e(alt)}" width="{width}">'
    if mobile:
        return f'<picture><source media="(max-width: 600px)" srcset="assets/{name}-m.svg">{img}</picture>'
    return img

# ---------- cover ----------
def hero(m):
    w, pad = (420, 24) if m else (880, 40)
    words = P["name"].split()
    lines = [words[0], " ".join(words[1:])] if len(words) > 1 else words
    size = min(72 if m else 96, int((w - 2 * pad if m else 560) / (max(map(len, lines)) * .56)))
    b = text(pad, 46, "PORTFOLIO", 11, T["mute"], spacing=3)
    b += text(w - pad, 46, P["location"].upper(), 11, T["mute"], spacing=3, anchor="end")
    b += line(pad, 64, w - pad, 64)
    y = 88 + size
    for i, s in enumerate(lines):
        b += text(pad - 3, y + i * size * .98, s, size, T["ink"], SERIF, -1.5, italic=i == 1)
    y += (len(lines) - 1) * size * .98 + 40
    b += line(pad, y, pad + 40, y, T["accent"], 2)
    b += text(pad, y + 30, P["role"].upper(), 12, T["accent"], spacing=3)
    wrapped = textwrap.wrap(P["tagline"], 34 if m else 70)
    for i, s in enumerate(wrapped):
        b += text(pad, y + 62 + i * 27, s, 19, T["mute"], SERIF, italic=True)
    end = y + 62 + (len(wrapped) - 1) * 27
    if m:
        h = end + 44
    else:
        cx, cy = 744, 210
        b += f'<circle cx="{cx}" cy="{cy}" r="76" fill="none" stroke="{T["rule"]}"/>'
        b += f'<path d="M{cx} {cy-76}A76 76 0 0 1 {cx+76} {cy}L{cx} {cy}Z" fill="{T["accent"]}" opacity=".9"/>'
        b += line(cx - 96, cy, cx + 96, cy) + line(cx, cy - 96, cx, cy + 96)
        ry = end + 44
        b += line(pad, ry, w - pad, ry)
        slot = (w - 2 * pad) / len(SECTIONS)
        for i, (_, short) in enumerate(SECTIONS):
            b += text(pad + i * slot, ry + 30, f"{i+1:02d}", 11, T["accent"], spacing=2)
            b += text(pad + 24 + i * slot, ry + 30, short.upper(), 11, T["mute"], spacing=2)
        h = ry + 54
    return svg(w, h, b, f'{P["name"]}, {P["role"]}. {P["tagline"]}')

def footer(m):
    w, h = (420, 150) if m else (880, 160)
    b = line(w / 2 - 20, 40, w / 2 + 20, 40, T["accent"], 2)
    b += text(w / 2, 82, P["closing"], 19 if m else 22, T["ink"], SERIF, anchor="middle", italic=True)
    b += text(w / 2, 118, f'{P["name"]}  ·  {dt.date.today().year}'.upper(), 10, T["mute"], spacing=3, anchor="middle")
    return svg(w, h, b, P["closing"], T["panel"])

def heading(num, title, m):
    w, h, pad = (420, 60, 24) if m else (880, 68, 40)
    b = text(pad, h - 24, f"{num:02d}", 12, T["accent"], spacing=2)
    b += text(pad + 38, h - 22, title, 26 if m else 28, T["ink"], SERIF)
    b += line(pad, h - 1, w - pad, h - 1)
    return svg(w, h, b, f"{num:02d} {title}", border=False)

# ---------- project covers ----------
def cover(i, pr, m):
    w, h, pad = (420, 190, 24) if m else (880, 270, 40)
    a, r = T["accent"], T["rule"]
    b = text(pad, 40, f"CASE STUDY {i+1:02d}", 11, a, spacing=3)
    b += text(w - pad, 40, pr["kind"].upper(), 11, T["mute"], spacing=3, anchor="end")
    b += line(pad, 58, w - pad, 58)
    size = min(40 if m else 58, int((w - 2 * pad if m else 520) / (max(len(pr["name"]), 1) * .52)))
    b += text(pad, h - 38, pr["name"], size, T["ink"], SERIF, -.5)
    if not m:
        x, y, k = 652, 92, i % 3
        if k == 0:
            for n in range(3):
                on = n == 1
                b += f'<circle cx="{x+40+n*48}" cy="{y+68}" r="44" fill="{a if on else "none"}" stroke="{a if on else T["mute"]}" opacity="{.85 if on else .5}"/>'
        elif k == 1:
            for n, v in enumerate([48, 80, 64, 136, 104, 92]):
                b += f'<rect x="{x+n*32}" y="{y+136-v}" width="20" height="{v}" fill="{a if n==3 else r}"/>'
        else:
            for n in range(24):
                b += f'<rect x="{x+(n%6)*32}" y="{y+(n//6)*36}" width="24" height="28" fill="{a if n==9 else "none"}" stroke="{T["mute"] if n==9 else r}"/>'
    return svg(w, h, b, f'{pr["name"]}, {pr["kind"]}', T["panel"])

# ---------- technology index ----------
_COLORS = None

def brand_color(slug):
    """Official brand colour, or the page ink when the brand colour would vanish on dark."""
    global _COLORS
    if _COLORS is None:
        try:
            with urllib.request.urlopen(DATA, timeout=30) as r:
                _COLORS = {i["slug"]: i["hex"] for i in json.load(r)}
        except Exception as err:
            print(f"brand colours unavailable ({err}); using off-white icons")
            _COLORS = {}
    hx = _COLORS.get(slug)
    if not hx:
        return T["ink"]
    lin = lambda v: (v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4
    rgb = [lin(int(hx[i:i + 2], 16)) for i in (0, 2, 4)]
    lum = .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
    return "#" + hx if lum >= .08 else T["ink"]

def icon_path(slug):
    if not slug:
        return None
    try:
        with urllib.request.urlopen(ICONS.format(slug), timeout=20) as r:
            return re.search(r'<path d="([^"]+)"', r.read().decode()).group(1), brand_color(slug)
    except Exception as err:
        print(f"icon '{slug}' unavailable ({err}); using initial")
        return None

def index(cats, paths, m):
    w, pad = (420, 24) if m else (880, 40)
    per, x0, step = (4, pad, 92) if m else (6, 260, 100)
    b, y = "", 0
    for ci, (cat, items) in enumerate(cats.items()):
        rows = max((len(items) - 1) // per + 1, 1)
        if ci:
            b += line(pad, y, w - pad, y)
        b += text(pad, y + 36, f"{ci+1:02d}", 11, T["accent"], spacing=2)
        if m:
            b += text(pad + 34, y + 38, cat, 20, T["ink"], SERIF)
            ty, bh = y + 58, 58 + rows * 92 + 4
        else:
            b += text(pad, y + 68, cat, 22, T["ink"], SERIF)
            ty, bh = y + 24, 24 + rows * 92 + 16
        for k, ((label, _), ic) in enumerate(zip(items, paths[cat])):
            x, yy = x0 + (k % per) * step, ty + (k // per) * 92
            b += f'<rect x="{x+.5}" y="{yy+.5}" width="63" height="63" rx="2" fill="{T["panel"]}" stroke="{T["rule"]}"/>'
            if ic:
                b += f'<path transform="translate({x+17} {yy+17}) scale(1.25)" fill="{ic[1]}" d="{ic[0]}"/>'
            else:
                b += text(x + 32, yy + 41, label[:1].upper(), 24, T["mute"], SERIF, anchor="middle", italic=True)
            b += text(x + 32, yy + 82, label if len(label) < 15 else label[:13] + "…", 11, T["mute"], anchor="middle")
        y += bh
    alt = "Technology index. " + " ".join(f'{c}: {", ".join(n for n, _ in it)}.' for c, it in cats.items())
    return svg(w, y, b, alt)

# ---------- activity ----------
def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token or os.environ.get("GITHUB_ACTIONS") != "true":
        return None
    q = """query($u:String!){user(login:$u){followers{totalCount}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{field:STARGAZERS,direction:DESC}){totalCount nodes{stargazerCount}}
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": os.environ.get("GH_USER") or P["username"]}}).encode(),
        {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if res.get("errors") or not res["data"]["user"]:
        raise SystemExit(f"GitHub API error: {res.get('errors')}")
    return res["data"]["user"]

def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    tail = days[:-1] if days and not days[-1]["contributionCount"] else days
    cur = 0
    for d in reversed(tail):
        if not d["contributionCount"]:
            break
        cur += 1
    return cur, best

def activity(u, m):
    w, pad = (420, 24) if m else (880, 40)
    weeks, stats = [], ["–"] * 4
    if u:
        cal = u["contributionsCollection"]["contributionCalendar"]
        weeks = [x["contributionDays"] for x in cal["weeks"]]
        cur, best = streaks([d for x in weeks for d in x])
        stats = [f'{cal["totalContributions"]:,}', str(cur), str(best), str(u["repositories"]["totalCount"])]
    labels = ["CONTRIBUTIONS", "CURRENT STREAK", "LONGEST STREAK", "PUBLIC REPOS"]
    cols = 2 if m else 4
    cw = (w - 2 * pad) / cols
    b = ""
    for i, (v, lab) in enumerate(zip(stats, labels)):
        x, y = pad + (i % cols) * cw, 28 + (i // cols) * 96
        b += line(x, y, x + cw - 20, y)
        b += text(x, y + 48, v, 40, T["ink"], SERIF) + text(x, y + 72, lab, 10, T["mute"], spacing=2)
    top = 28 + ((len(stats) - 1) // cols + 1) * 96 + 16
    n = 26 if m else 53
    step = (w - 2 * pad) / n
    shown = weeks[-n:]
    names = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    for c in range(n):
        days = shown[c] if c < len(shown) else []
        by = {(dt.date.fromisoformat(d["date"]).weekday() + 1) % 7: d for d in days}
        for r in range(7):
            if u and r not in by:
                continue
            lvl = names.index(by[r]["contributionLevel"]) if r in by else 0
            b += f'<rect x="{pad+c*step:.1f}" y="{top+r*step:.1f}" width="{step-3:.1f}" height="{step-3:.1f}" rx="1.5" fill="{T["heat"][lvl]}"/>'
    y = top + 7 * step + 28
    note = (f"{'LAST 26 WEEKS' if m else 'THE PAST YEAR'}  ·  UPDATED {dt.date.today():%d %b %Y}"
            if u else "AWAITING THE FIRST UPDATE")
    b += text(pad, y, note.upper(), 10, T["mute"], spacing=2)
    alt = "GitHub activity: " + ", ".join(f"{l.lower()} {v}" for l, v in zip(labels, stats))
    return svg(w, y + 24, b, alt, T["panel"])

# ---------- README ----------
def main():
    ASSETS.mkdir(exist_ok=True)
    for f in ASSETS.glob("*.svg"):
        f.unlink()
    data = fetch()
    cats = P["toolkit"]
    paths = {c: [icon_path(s) for _, s in items] for c, items in cats.items()}
    for m, suf in ((False, ""), (True, "-m")):
        write("hero" + suf, hero(m))
        write("footer" + suf, footer(m))
        write("index" + suf, index(cats, paths, m))
        write("activity" + suf, activity(data, m))
        for i, pr in enumerate(P["projects"]):
            write(f"project-{i+1}{suf}", cover(i, pr, m))
        for n, (title, _) in enumerate(SECTIONS, 1):
            write(f"h{n}{suf}", heading(n, title, m))

    out = ["<!-- Generated by build.py. Edit profile.json, not this file. -->", "",
           pic("hero", f'{P["name"]}, {P["role"]}. {P["tagline"]}', True), "", "<br>", "",
           f'<p>{e(P["intro"])}</p>', ""]
    def section(n):
        out.extend(["<br>", "", f'<h3>{pic(f"h{n}", SECTIONS[n-1][0], True)}</h3>', ""])

    section(1)
    for k, v in P["about"].items():
        out += [f"<p><sub>{e(k.upper())}</sub><br>{e(v)}</p>", ""]
    section(2)
    for i, pr in enumerate(P["projects"]):
        links = f'<a href="{e(pr["repo"])}">Repository&nbsp;↗</a>'
        if pr.get("demo"):
            links += f'&emsp;<a href="{e(pr["demo"])}">Live demo&nbsp;↗</a>'
        out += [f'<a href="{e(pr["repo"])}">{pic(f"project-{i+1}", pr["name"] + ", case study", True)}</a>', "",
                f'<p><strong>{e(pr["name"])}</strong> — {e(pr["summary"])}</p>', "",
                f'<sub>BUILT WITH&emsp;{e("  ·  ".join(pr["stack"]))}</sub><br>', links, "", "<br>", ""]
    section(3)
    out += [pic("index", "Technology index", True), ""]
    section(4)
    for i, (topic, note) in enumerate(P["exploring"]):
        out += [f"<p><sub>{i+1:02d}</sub>&emsp;<strong>{e(topic)}</strong><br><em>{e(note)}</em></p>", ""]
    section(5)
    out += [pic("activity", "GitHub statistics, contribution streak and contribution graph", True), ""]
    section(6)
    out += ["<p>" + "&emsp;·&emsp;".join(f'<a href="{e(u)}">{e(k)}</a>' for k, u in P["links"].items() if u) + "</p>", "",
            "<br>", "", pic("footer", P["closing"], True), ""]
    (ROOT / "README.md").write_text("\n".join(out), encoding="utf-8")

if __name__ == "__main__":
    main()
