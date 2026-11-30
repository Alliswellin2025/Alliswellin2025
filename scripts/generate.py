#!/usr/bin/env python3
"""
Live profile generator (stdlib + optional Pillow). Runs in GitHub Actions every 30 min and
redraws every card in assets/ from your real GitHub + LeetCode data.

  python scripts/generate.py            # real data (needs GH_TOKEN)
  python scripts/generate.py --demo     # real public calendar + sample numbers (no token)
"""
import base64, datetime as dt, heapq, io, json, math, os, pathlib, random, re, sys, textwrap, urllib.request
from html import escape as esc

# ───────────────────────── EDIT THESE ─────────────────────────
USER = os.environ.get("GH_USER", "Alliswellin2025")
LC_USER = os.environ.get("LEETCODE_USER", "ASHISH_141")
NAME = "ASHISH SINGH"
HERO_LINES = ["Computer Science and Engineering with AI", "Learning Something New Every Day",
              "Building Ideas Into Useful Software", "Exploring AI One Project at a Time"]
# title, subtitle, description, chips, colour1, colour2, repo name (None = coming soon)
PROJECTS = [
 ("ABHYASA", "Habit building · Personal progress", "A habit-tracking web application focused on building routines and visualizing progress through a dashboard, habit cards, and progress tracking.", ["Python", "Django", "SQLite"], "#10B981", "#064E3B", None),
 ("TravelLoop", "AI-powered travel planning", "A collaborative travel-planning project focused on itinerary creation, budgeting, trip organization, and travel experiences.", ["Odoo", "AI", "Hackathon"], "#06B6D4", "#1E3A8A", "Traveloop-Odoo"),
 ("LearnHub", "E-learning platform", "An e-learning project centered on digital learning and course-based experiences.", ["HTML", "E-Learning"], "#8B5CF6", "#3B1D7A", "E-Learning"),
 ("C.O.N.D.U.I.T", "Multi-agent AI orchestration", "A collaborative project exploring coordinated query processing and orchestration across AI models.", ["Python", "Multi-agent", "AI"], "#EC4899", "#6B1245", "C.O.N.D.U.I.T"),
 ("Music & Academic Performance", "Data analysis · Academic project", "An academic project exploring the relationship between music preferences while studying and academic performance.", ["Python", "Jupyter", "Statistics"], "#F59E0B", "#78350F", "StatisticsProject01"),
 ("HHGoa Builder ID", "Hackathon project", "A project repository associated with the HHGoa hackathon.", ["Hackathon"], "#F97316", "#7C2D12", "HHGoa-Builder-ID"),
]
FOCUS = [("Artificial Intelligence", "Learning core concepts and exploring practical applications", "AI", "#06B6D4", "#1E3A8A"),
         ("Software Engineering", "Building useful applications and improving code quality", "</>", "#8B5CF6", "#3B1D7A"),
         ("Problem Solving", "Practicing algorithms, data structures, and analytical thinking", "O(n)", "#F59E0B", "#78350F"),
         ("Project Building", "Turning ideas into working prototypes and learning through the process", "→", "#EC4899", "#6B1245")]
STACK = [("LANGUAGES", "#06B6D4", [("Python", "#3776AB"), ("Java", "#E76F00"), ("C", "#5C6BC0"), ("C++", "#00599C"), ("JavaScript", "#F7DF1E")]),
         ("WEB & APPLICATION DEVELOPMENT", "#8B5CF6", [("HTML", "#E34F26"), ("CSS", "#1572B6"), ("Django", "#0C4B33"), ("Spring", "#6DB33F")]),
         ("DATABASES, WORKFLOW & TOOLS", "#EC4899", [("SQLite", "#0F80CC"), ("MySQL", "#4479A1"), ("Git", "#F05032"), ("GitHub", "#6E7681"), ("Jupyter", "#F37626"), ("VS Code", "#007ACC")])]
NAV = [("About", "#06B6D4", "#1E3A8A"), ("Dashboard", "#3B82F6", "#1E3A8A"), ("LeetCode", "#F59E0B", "#78350F"), ("Activity", "#10B981", "#064E3B"),
       ("Projects", "#EC4899", "#6B1245"), ("Stack", "#8B5CF6", "#3B1D7A"), ("Focus", "#F97316", "#7C2D12"), ("Connect", "#0A66C2", "#0B2A57")]
# ──────────────────────────────────────────────────────────────

TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
OUT = pathlib.Path(os.environ.get("OUT_DIR", "assets"))
DEMO = "--demo" in sys.argv or "--mock" in sys.argv
BG, PANEL, STROKE, TEXT, MUTED = "#0B1020", "#111936", "#1F2A52", "#E6EDF7", "#8EA0C8"
CYAN, VIOLET, PINK, AMBER, GREEN = "#22D3EE", "#A78BFA", "#F472B6", "#FBBF24", "#34D399"
SANS = "'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Fira Code',SFMono-Regular,Consolas,'Liberation Mono',monospace"
HEAT = ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"]  # GitHub dark greens: brighter = more contributions


# ───────────────────────── helpers ─────────────────────────
def _rgb(h): h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def mix(a, b, t): x, y = _rgb(a), _rgb(b); return "#%02x%02x%02x" % tuple(round(x[i] + (y[i] - x[i]) * t) for i in range(3))
def n(x): return f"{int(x):,}"
def est(t, sz, bold=False): return len(t) * sz * (0.62 if bold else 0.56)
def post(url, payload, headers=None):
    r = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "profile-live", **(headers or {})})
    return json.load(urllib.request.urlopen(r, timeout=30))
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-live"}), timeout=30).read().decode("utf-8", "replace")

def T(x, y, t, sz=12, fill=TEXT, w=400, a="start", ls=0, font=None, extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" fill="{fill}" text-anchor="{a}"' + (f' letter-spacing="{ls}"' if ls else "")
            + (f' font-family="{font}"' if font else "") + f"{extra}>{esc(t)}</text>")


class Svg:
    def __init__(s, w, h): s.w, s.h, s.defs, s.body, s.k = w, h, [], [], 0
    def add(s, *x): s.body.extend(x)
    def uid(s): s.k += 1; return f"i{s.k}"
    def grad(s, c1, c2, x2=0.9, y2=1):
        i = s.uid(); s.defs.append(f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'); return f"url(#{i})"
    def tile(s, x, y, w, h, c1, c2, r=16, depth=4, gloss=True):
        """3D rounded block: dark base (thickness) + gradient face + bright rim + glossy top."""
        s.add(f'<rect x="{x}" y="{y+depth}" width="{w}" height="{h}" rx="{r}" fill="{mix(c2, "#000000", .55)}"/>',
              f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{s.grad(c1, c2)}"/>',
              f'<rect x="{x+.75}" y="{y+.75}" width="{w-1.5}" height="{h-1.5}" rx="{max(r-.75, 1)}" fill="none" stroke="{mix(c1, "#ffffff", .5)}" stroke-opacity=".85" stroke-width="1.5"/>')
        if gloss: s.add(f'<rect x="{x+3}" y="{y+2.5}" width="{w-6}" height="{h*.46:.1f}" rx="{max(r-3, 2)}" fill="url(#gloss)"/>')
    def chip(s, x, y, label, c1, c2, ink="#fff", h=26, sz=11, px=12, bold=True, dot=None):
        w = est(label, sz, bold) + 2 * px + (14 if dot else 0)
        s.tile(x, y, w, h, c1, c2, r=h / 2, depth=3)
        if dot: s.add(f'<circle cx="{x+px+3}" cy="{y+h/2}" r="4" fill="{dot}" stroke="#fff" stroke-opacity=".8"/>')
        s.add(T(x + w / 2 + (7 if dot else 0), y + h / 2 + sz * .36, label, sz, ink, 700 if bold else 500, "middle", .4)); return w
    def shine(s, x, y, w, h, r, delay=0, dur=5):
        i = s.uid(); s.defs.append(f'<clipPath id="{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
        s.add(f'<g clip-path="url(#{i})"><polygon points="0,{y-10} 70,{y-10} 40,{y+h+10} -30,{y+h+10}" fill="url(#shine)"><animateTransform attributeName="transform" type="translate" '
              f'values="{x-120} 0;{x+w+120} 0;{x+w+120} 0" keyTimes="0;.4;1" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></polygon></g>')
    def panel(s, title, right=""):
        i = s.uid(); s.defs.append(f'<linearGradient id="{i}" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset=".6" stop-color="{VIOLET}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>')
        s.add(f'<rect x=".5" y=".5" width="{s.w-1}" height="{s.h-1}" rx="22" fill="{BG}" stroke="{STROKE}"/><rect x="28" y="0" width="{s.w-56}" height="2.5" rx="1.2" fill="url(#{i})"/>',
              f'<circle cx="42" cy="38" r="4" fill="{GREEN}"><animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>',
              T(56, 42, title, 11, CYAN, 800, ls=3), T(s.w - 40, 42, right, 10.5, MUTED, 400, "end"))
    def render(s, label=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{esc(label)}">'
                f'<defs>{"".join(s.defs)}<linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".40"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                f'<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".26"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                f'<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
                f'<style>text{{font-family:{SANS}}}</style>{"".join(s.body)}</svg>\n')


def write(name, svg):
    OUT.mkdir(parents=True, exist_ok=True); (OUT / name).write_text(svg.render(name) if isinstance(svg, Svg) else svg, encoding="utf-8"); print("  wrote", name)


# ───────────────────────── data ─────────────────────────
GH_Q = """query($login:String!){ user(login:$login){ name createdAt followers{totalCount} following{totalCount}
 allRepos: repositories(ownerAffiliations:OWNER){totalCount}
 repos: repositories(ownerAffiliations:OWNER,first:60,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name isFork stargazerCount forkCount pushedAt primaryLanguage{name color}
   languages(first:6,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{ totalCommitContributions totalPullRequestContributions totalIssueContributions totalPullRequestReviewContributions
   contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount contributionLevel weekday } } } } } }"""
LV = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def scrape_calendar(user):
    """Public fallback: GitHub's own contributions fragment (same data as the profile graph)."""
    h = get(f"https://github.com/users/{user}/contributions")
    tips = dict(re.findall(r'<tool-tip[^>]*?for="([^"]+)"[^>]*>\s*([^<]*?)\s*</tool-tip>', h))
    days = []
    for m in re.finditer(r'<td[^>]*?data-date="([^"]+)"[^>]*?id="contribution-day-component-(\d+)-(\d+)"[^>]*?data-level="(\d)"', h):
        d, row, wk, lv = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
        t = tips.get(f"contribution-day-component-{row}-{wk}", ""); c = re.match(r"(\d+) contribution", t)
        days.append({"d": d, "c": int(c.group(1)) if c else (0 if lv == 0 else 1), "lv": lv, "wk": wk, "row": row})
    return days


def streaks(days):
    cs = [x["c"] for x in days]; best = cur = 0
    for c in cs: cur = cur + 1 if c else 0; best = max(best, cur)
    i = len(cs) - 1
    if i >= 0 and cs[i] == 0: i -= 1
    cur = 0
    while i >= 0 and cs[i]: cur += 1; i -= 1
    return cur, best


def load_github():
    base = {"name": USER, "since": "2025", "followers": 4, "following": 4, "repos": 7, "own": 5, "stars": 0, "forks": 0, "commits": 12, "prs": 0, "issues": 0, "reviews": 0,
            "langs": [("Jupyter Notebook", "#DA5B0B", 90.15), ("HTML", "#E34C26", 6.29), ("CSS", "#563D7C", 3.56)], "repo": {}}
    if DEMO or not TOKEN:
        try: base["days"] = scrape_calendar(USER)
        except Exception as e: print("  calendar scrape failed:", e); base["days"] = []
        if not base["days"]:
            rnd = random.Random(4); d0 = dt.date.today() - dt.timedelta(days=364); d0 -= dt.timedelta(days=(d0.weekday() + 1) % 7)
            base["days"] = [{"d": (d0 + dt.timedelta(i)).isoformat(), "c": (c := 0 if rnd.random() < .8 else rnd.randint(1, 9)), "lv": 0 if not c else min(4, 1 + c // 3), "wk": i // 7, "row": i % 7} for i in range(371)]
        base["total"] = sum(x["c"] for x in base["days"])
        base["repo"] = {"Traveloop-Odoo": (0, 0, "JavaScript", "#F1E05A", 9), "C.O.N.D.U.I.T": (0, 0, "Python", "#3572A5", 12), "E-Learning": (0, 0, "HTML", "#E34C26", 30),
                        "StatisticsProject01": (0, 0, "Jupyter Notebook", "#DA5B0B", 20), "HHGoa-Builder-ID": (0, 0, None, None, 3)}
        return base
    r = post("https://api.github.com/graphql", {"query": GH_Q, "variables": {"login": USER}}, {"Authorization": f"bearer {TOKEN}"})
    u = (r.get("data") or {}).get("user")
    if not u: sys.exit(f"GitHub API error: {r.get('errors', r)}")
    cc, cal = u["contributionsCollection"], u["contributionsCollection"]["contributionCalendar"]
    days = [{"d": d["date"], "c": d["contributionCount"], "lv": LV[d["contributionLevel"]], "wk": wi, "row": d["weekday"]} for wi, w in enumerate(cal["weeks"]) for d in w["contributionDays"]]
    langs, stars, forks, repo = {}, 0, 0, {}
    now = dt.datetime.now(dt.timezone.utc)
    for x in u["repos"]["nodes"]:
        pl = x["primaryLanguage"] or {}
        ago = (now - dt.datetime.fromisoformat(x["pushedAt"].replace("Z", "+00:00"))).days if x["pushedAt"] else 0
        repo[x["name"]] = (x["stargazerCount"], x["forkCount"], pl.get("name"), pl.get("color"), ago)
        if x["isFork"]: continue
        stars += x["stargazerCount"]; forks += x["forkCount"]
        for e in x["languages"]["edges"]:
            c = langs.setdefault(e["node"]["name"], [0, e["node"]["color"] or MUTED]); c[0] += e["size"]
    tot = sum(v[0] for v in langs.values()) or 1
    base.update(name=u["name"] or USER, since=u["createdAt"][:4], followers=u["followers"]["totalCount"], following=u["following"]["totalCount"], repos=u["allRepos"]["totalCount"],
                own=sum(1 for x in u["repos"]["nodes"] if not x["isFork"]), stars=stars, forks=forks, commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                issues=cc["totalIssueContributions"], reviews=cc["totalPullRequestReviewContributions"], total=cal["totalContributions"], days=days, repo=repo,
                langs=sorted(((k, v[1], 100 * v[0] / tot) for k, v in langs.items()), key=lambda t: -t[2]))
    return base


LC_B = "query($u:String!){allQuestionsCount{difficulty count} matchedUser(username:$u){profile{ranking} submitStatsGlobal{acSubmissionNum{difficulty count}}}}"
LC_X = "query($u:String!){userContestRanking(username:$u){rating attendedContestsCount} matchedUser(username:$u){userCalendar{streak totalActiveDays} submissionCalendar}}"
LC_T = "query($u:String!){matchedUser(username:$u){tagProblemCounts{fundamental{tagName problemsSolved} intermediate{tagName problemsSolved} advanced{tagName problemsSolved}}}}"


def load_leetcode():
    if DEMO and not os.environ.get("LC_REAL"):
        rnd = random.Random(3); now = int(dt.datetime.now(dt.timezone.utc).timestamp())
        return {"solved": {"Easy": 42, "Medium": 26, "Hard": 4}, "total": {"Easy": 880, "Medium": 1840, "Hard": 830}, "rank": 184233, "rating": None, "streak": 3, "active": 24,
                "tags": [("Array", 28), ("String", 19), ("Hash Table", 15), ("Math", 12), ("Two Pointers", 9), ("DP", 6)], "calendar": {str(now - 86400 * i): rnd.randint(1, 5) for i in range(300) if rnd.random() < .12}}
    H = {"Referer": "https://leetcode.com", "Origin": "https://leetcode.com"}
    q = lambda s: post("https://leetcode.com/graphql", {"query": s, "variables": {"u": LC_USER}}, H)["data"]
    try:
        r = q(LC_B); mu = r["matchedUser"]; sv = {x["difficulty"]: x["count"] for x in mu["submitStatsGlobal"]["acSubmissionNum"]}; tt = {x["difficulty"]: x["count"] for x in r["allQuestionsCount"]}
        o = {"solved": {k: sv.get(k, 0) for k in ("Easy", "Medium", "Hard")}, "total": {k: tt.get(k, 1) for k in ("Easy", "Medium", "Hard")}, "rank": mu["profile"]["ranking"], "rating": None, "streak": None, "active": None, "tags": [], "calendar": {}}
    except Exception as e: print("  leetcode failed:", e); return None
    try:
        x = q(LC_X); cr = x.get("userContestRanking"); m = x.get("matchedUser") or {}
        if cr: o["rating"] = round(cr["rating"])
        if m.get("userCalendar"): o["streak"], o["active"] = m["userCalendar"]["streak"], m["userCalendar"]["totalActiveDays"]
        if m.get("submissionCalendar"): o["calendar"] = json.loads(m["submissionCalendar"])
    except Exception as e: print("  leetcode extras skipped:", e)
    try:
        t = (q(LC_T).get("matchedUser") or {}).get("tagProblemCounts") or {}
        o["tags"] = sorted([(i["tagName"], i["problemsSolved"]) for l in t.values() for i in l if i["problemsSolved"]], key=lambda z: -z[1])[:6]
    except Exception as e: print("  leetcode tags skipped:", e)
    return o


# ───────────────────────── hero ─────────────────────────
def banner_b64(width=1400):
    p = OUT / "banner01.png"
    if not p.exists(): return None
    try:
        from PIL import Image
        im = Image.open(p).convert("RGBA"); im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "PNG", optimize=True); d = b.getvalue()
        if len(d) > 700_000: b = io.BytesIO(); im.quantize(256, method=Image.FASTOCTREE, dither=Image.NONE).save(b, "PNG", optimize=True); d = b.getvalue()
        return base64.b64encode(d).decode(), im.width, im.height
    except Exception as e:
        print("  pillow unavailable, embedding original:", e); d = p.read_bytes(); return (base64.b64encode(d).decode(), 2172, 724) if len(d) < 1_500_000 else None


def hero(gh, lc, cur):
    W, H = 1200, 590; s = Svg(W, H); rnd = random.Random(11)
    s.defs.append(f'<linearGradient id="hbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070B16"/><stop offset="1" stop-color="#0E1530"/></linearGradient>'
                  f'<linearGradient id="hbd" x1="0" x2="1"><stop offset="0" stop-color="#FB923C"/><stop offset=".5" stop-color="{PINK}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>'
                  + "".join(f'<radialGradient id="{i}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c, o in (("ga", "#FB923C", .5), ("gb", CYAN, .42), ("gc", VIOLET, .34)))
                  + f'<clipPath id="hp"><rect width="{W}" height="{H}" rx="28"/></clipPath>')
    s.add(f'<g clip-path="url(#hp)"><rect width="{W}" height="{H}" fill="url(#hbg)"/>')
    for cx, cy, rx, ry, g, d in ((330, 250, 380, 230, "ga", 6), (880, 260, 400, 230, "gb", 7), (600, 120, 440, 160, "gc", 9)):
        s.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#{g})"><animate attributeName="opacity" values=".5;1;.5" dur="{d}s" repeatCount="indefinite"/></ellipse>')
    # neural network: layers of nodes, faint edges, signals travelling along them
    layers = [[(70 + li * 151, rnd.randint(40, H - 40)) for _ in range(6)] for li in range(8)]
    edges = []
    for a, b in zip(layers, layers[1:]):
        for p in a:
            for q in rnd.sample(b, 2): edges.append((p, q))
    for (x1, y1), (x2, y2) in edges: s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{CYAN}" stroke-opacity=".10"/>')
    for (x1, y1), (x2, y2) in rnd.sample(edges, 34):
        d = rnd.uniform(1.6, 3.6); c = rnd.choice((CYAN, "#FB923C", VIOLET, PINK))
        s.add(f'<circle r="2.6" fill="{c}" filter="url(#glow)"><animateMotion path="M{x1} {y1} L{x2} {y2}" dur="{d:.1f}s" begin="-{rnd.uniform(0, d):.1f}s" repeatCount="indefinite"/></circle>')
    for l in layers:
        for x, y in l: s.add(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{CYAN}" fill-opacity=".55"><animate attributeName="r" values="2.4;4;2.4" dur="{rnd.uniform(2, 5):.1f}s" repeatCount="indefinite"/></circle>')
    s.add("</g>")
    b = banner_b64(); iy = 64
    if b:
        data, bw, bh = b; iw = 1100; ih = round(bh * iw / bw); ix = (W - iw) // 2; fx, fy, fw, fh = ix - 14, iy - 14, iw + 28, ih + 28
        for sw, op in ((16, .10), (7, .16), (1.5, .8)): s.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="30" fill="none" stroke="url(#hbd)" stroke-width="{sw}" opacity="{op}"/>')
        for k, (col, off) in enumerate(((CYAN, 0), ("#FB923C", -50))):
            for sw, op in ((14, .18), (6, .5), (2.5, 1)):
                s.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="30" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" pathLength="100" stroke-dasharray="9 91" stroke-dashoffset="{off}" opacity="{op}">'
                      f'<animate attributeName="stroke-dashoffset" from="{off}" to="{off-100}" dur="7s" repeatCount="indefinite"/></rect>')
        s.add(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -7;0 0" dur="6s" repeatCount="indefinite"/><image x="{ix}" y="{iy}" width="{iw}" height="{ih}" href="data:image/png;base64,{data}" xlink:href="data:image/png;base64,{data}"/></g>')
    else: ih = 367; s.add(T(W / 2, iy + 200, NAME, 80, "#fff", 800, "middle"))
    N, TT, fs = len(HERO_LINES), 4.6 * len(HERO_LINES), 26; ty = iy + ih + 66
    for i, line in enumerate(HERO_LINES):
        L = len(line) * fs * .6; x0 = (W - L - 30) / 2 + 30; st, ln = i / N, 1 / N; kt = f"0;{st:.4f};{st+.42*ln:.4f};{st+.9*ln:.4f};{st+.93*ln:.4f};1"
        s.add(f'<clipPath id="tw{i}"><rect x="{x0-4:.1f}" y="{ty-fs}" height="{fs*1.5:.0f}" width="0"><animate attributeName="width" values="0;0;{L+8:.1f};{L+8:.1f};0;0" keyTimes="{kt}" dur="{TT}s" repeatCount="indefinite"/></rect></clipPath>'
              f'<g clip-path="url(#tw{i})"><text x="{x0-30:.1f}" y="{ty}" font-size="{fs}" font-weight="700" fill="{CYAN}" font-family="{MONO}">❯</text>'
              f'<text x="{x0:.1f}" y="{ty}" font-size="{fs}" font-weight="600" fill="{TEXT}" font-family="{MONO}" textLength="{L:.1f}" lengthAdjust="spacingAndGlyphs">{esc(line)}</text></g>'
              f'<rect y="{ty-fs+3}" width="3" height="{fs}" fill="#FB923C" x="{x0:.1f}" opacity="0"><animate attributeName="x" values="{x0:.1f};{x0:.1f};{x0+L+6:.1f};{x0+L+6:.1f};{x0:.1f};{x0:.1f}" keyTimes="{kt}" dur="{TT}s" repeatCount="indefinite"/>'
              f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{TT}s" repeatCount="indefinite"/></rect>')
    live = f"LIVE  ·  {gh['followers']} followers  ·  {gh['repos']} repos  ·  {cur}-day streak" + (f"  ·  {sum(lc['solved'].values())} solved on LeetCode" if lc else "")
    s.add(f'<circle cx="{W/2-est(live,12)/2-14:.0f}" cy="{H-34}" r="4" fill="{GREEN}" filter="url(#glow)"><animate attributeName="opacity" values="1;.25;1" dur="2s" repeatCount="indefinite"/></circle>',
          T(W / 2, H - 30, live, 12, MUTED, 500, "middle", 1.6), f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="28" fill="none" stroke="{STROKE}"/>')
    write("hero.svg", s)


# ───────────────────────── buttons & chips ─────────────────────────
GHP = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")


LCP = ("M13.483 0a1.374 1.374 0 0 0-.961.438L7.116 6.226l-3.854 4.126a5.266 5.266 0 0 0-1.209 2.104 5.35 5.35 0 0 0-.125.513 5.527 5.527 0 0 0 .062 2.362 5.83 5.83 0 0 0 .349 1.017 5.938 5.938 0 0 0 1.271 1.818l4.277 4.193.039.038c2.248 2.165 5.852 2.133 8.063-.074l2.396-2.392c.54-.54.54-1.414.003-1.955a1.378 1.378 0 0 0-1.951-.003l-2.396 2.392a3.021 3.021 0 0 1-4.205.038l-.02-.019-4.276-4.193c-.652-.64-.972-1.469-.948-2.263a2.68 2.68 0 0 1 .066-.523 2.545 2.545 0 0 1 .619-1.164L9.13 8.114c1.058-1.134 3.204-1.27 4.43-.278l3.501 2.831c.593.48 1.461.387 1.94-.207a1.384 1.384 0 0 0-.207-1.943l-3.5-2.831c-.8-.647-1.766-1.045-2.774-1.202l2.015-2.158A1.384 1.384 0 0 0 13.483 0zm-2.866 12.815a1.38 1.38 0 0 0-1.38 1.382 1.38 1.38 0 0 0 1.38 1.382H20.79a1.38 1.38 0 0 0 1.38-1.382 1.38 1.38 0 0 0-1.38-1.382z")


def icon(kind, cx, cy):
    if kind == "gh": return f'<path transform="translate({cx-10} {cy-10}) scale(1.25)" d="{GHP}" fill="#fff"/>'
    if kind == "in": return f'<rect x="{cx-10}" y="{cy-10}" width="20" height="20" rx="5" fill="#fff"/><text x="{cx}" y="{cy+6}" text-anchor="middle" font-size="14" font-weight="800" fill="#0A66C2">in</text>'
    return f'<path transform="translate({cx-11.4} {cy-11.4}) scale(.95)" d="{LCP}" fill="#fff"/>'


def big_button(name, label, sub, c1, c2, ic, ink="#fff", delay=0):
    s = Svg(290, 88); x, y, w, h = 10, 8, 270, 60
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h+4}" rx="32" fill="none" stroke="{c1}" stroke-width="9"><animate attributeName="opacity" values=".08;.4;.08" dur="3s" begin="{delay}s" repeatCount="indefinite"/></rect>')
    s.tile(x, y, w, h, c1, c2, r=30, depth=6)
    s.add(f'<circle cx="{x+36}" cy="{y+30}" r="20" fill="#000" fill-opacity=".3"/>', icon(ic, x + 36, y + 30),
          T(x + 68, y + 28, label, 14.5, ink, 800, ls=.8), T(x + 68, y + 45, sub, 10.5, ink, 400, extra=' fill-opacity=".85"'),
          f'<text x="{x+w-30}" y="{y+37}" font-size="24" font-weight="800" fill="{ink}">›<animateTransform attributeName="transform" type="translate" values="0 0;5 0;0 0" dur="1.6s" repeatCount="indefinite"/></text>')
    s.shine(x, y, w, h, 30, delay, 4); write(name, s)


def nav_chips():
    for label, c1, c2 in NAV:
        w = round(est(label, 12, True) + 40); s = Svg(w + 8, 44); s.tile(4, 3, w, 32, c1, c2, r=16, depth=4)
        s.add(T(4 + w / 2, 24, label, 12, "#fff", 800, "middle", .5)); write(f"nav-{label.lower()}.svg", s)


def live_row(gh, lc, cur):
    items = [("REPOS", n(gh["repos"]), "#3B82F6", "#1E3A8A"), ("FOLLOWERS", n(gh["followers"]), "#8B5CF6", "#3B1D7A"), ("COMMITS · 12MO", n(gh["commits"]), "#10B981", "#064E3B"), ("STREAK", f"{cur}d", "#F97316", "#7C2D12")]
    if lc: items.append(("LEETCODE", f"{sum(lc['solved'].values())} solved", "#F59E0B", "#78350F"))
    ws = [est(a, 10, True) + len(a) * 1.1 + est(b, 14, True) + 58 for a, b, *_ in items]; W = round(sum(ws) + 12 * (len(items) - 1) + 20); s = Svg(W, 50); x = 10
    for (a, b, c1, c2), w in zip(items, ws):
        s.tile(x, 4, w, 34, c1, c2, r=17, depth=4); s.add(T(x + 16, 25, a, 10, "#fff", 700, ls=1, extra=' fill-opacity=".85"'), T(x + w - 16, 27, b, 14, "#fff", 800, "end")); x += w + 12
    write("live.svg", s)


def flow():
    s = Svg(520, 50); x = 6
    for i, (t, c1, c2) in enumerate((("CURIOSITY", "#06B6D4", "#1E3A8A"), ("ENGINEERING", "#8B5CF6", "#3B1D7A"), ("USEFUL THINGS", "#EC4899", "#6B1245"))):
        w = s.chip(x, 6, t, c1, c2, h=32, sz=11.5, px=16); x += w
        if i < 2: s.add(f'<text x="{x+14}" y="29" font-size="18" font-weight="800" fill="{MUTED}" text-anchor="middle">→<animate attributeName="opacity" values="1;.3;1" dur="1.8s" begin="{i*.5}s" repeatCount="indefinite"/></text>'); x += 28
    s.w = round(x + 6); write("flow.svg", s)


def divider():
    s = Svg(1000, 14); s.defs.append(f'<linearGradient id="dv" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".25" stop-color="{CYAN}"/><stop offset=".6" stop-color="{VIOLET}"/><stop offset=".85" stop-color="{PINK}"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></linearGradient>'
                                  f'<radialGradient id="dh"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    s.add('<rect x="0" y="5" width="1000" height="3" rx="1.5" fill="url(#dv)" opacity=".85"/>', '<ellipse cy="6.5" rx="60" ry="5" fill="url(#dh)"><animate attributeName="cx" from="-60" to="1060" dur="4.5s" repeatCount="indefinite"/></ellipse>'); write("divider.svg", s)


# ───────────────────────── dashboard ─────────────────────────
def dashboard(gh, cur, best):
    W, H = 920, 392; s = Svg(W, H); s.panel("DASHBOARD", f"@{USER} · live · {dt.date.today().isoformat()}")
    tiles = [("PUBLIC REPOS", n(gh["repos"]), f'{gh["own"]} original · {gh["repos"]-gh["own"]} forked', "#3B82F6", "#1E3A8A"), ("FOLLOWERS", n(gh["followers"]), f'following {gh["following"]}', "#8B5CF6", "#3B1D7A"),
             ("STARS EARNED", n(gh["stars"]), f'{gh["forks"]} forks of my work', "#F59E0B", "#78350F"), ("COMMITS · 12 MO", n(gh["commits"]), "across all repos", "#10B981", "#064E3B"),
             ("PULL REQUESTS", n(gh["prs"]), f'{gh["reviews"]} reviews given', "#EC4899", "#6B1245"), ("ISSUES", n(gh["issues"]), "opened · 12 months", "#06B6D4", "#0B4A5E"),
             ("CURRENT STREAK", f"{cur} d", f"longest {best} days", "#F97316", "#7C2D12"), ("CONTRIBUTIONS", n(gh["total"]), "last 12 months", "#6366F1", "#2E2A7A")]
    tw, th = 198, 86
    for i, (lab, val, sub, c1, c2) in enumerate(tiles):
        x, y = 40 + (i % 4) * (tw + 16), 70 + (i // 4) * (th + 18)
        s.add(f'<g><animate attributeName="opacity" from="0" to="1" dur=".6s" begin="{i*.08:.2f}s" fill="freeze"/>'); s.tile(x, y, tw, th, c1, c2, r=18, depth=5)
        s.add(T(x + 18, y + 27, lab, 10, "#fff", 700, ls=1.6, extra=' fill-opacity=".85"'), T(x + 18, y + 59, val, 30, "#fff", 800), T(x + 18, y + 76, sub, 10.5, "#fff", 400, extra=' fill-opacity=".8"'), "</g>"); s.shine(x, y, tw, th, 18, i * .6, 6)
    ly = 290; s.add(T(40, ly, "LANGUAGE SPECTRUM  ·  from my own repositories", 10, MUTED, 700, ls=1.6)); langs = gh["langs"][:6]; tot = sum(v for *_, v in langs) or 1
    if not langs: s.add(T(40, ly + 28, "no language data yet", 11, MUTED))
    else:
        s.add(f'<rect x="40" y="{ly+14}" width="840" height="18" rx="9" fill="#000" fill-opacity=".45"/><clipPath id="lb"><rect x="40" y="{ly+11}" width="840" height="18" rx="9"/></clipPath><g clip-path="url(#lb)">')
        x = 40.0
        for nm, col, v in langs: wd = 840 * v / tot; s.add(f'<rect x="{x:.1f}" y="{ly+11}" width="{wd+.6:.1f}" height="18" fill="{col}"/>'); x += wd
        s.add(f'<rect x="40" y="{ly+12}" width="840" height="8" fill="url(#gloss)"/></g>'); x = 40
        for nm, col, v in langs:
            lab = f"{nm}  {v:.1f}%"; w = est(lab, 11) + 34; s.tile(x, ly + 40, w, 28, mix(col, "#ffffff", .08), mix(col, "#000000", .55), r=14, depth=3, gloss=True)
            s.add(f'<circle cx="{x+14}" cy="{ly+54}" r="4.5" fill="{col}"/>', T(x + 26, ly + 58, lab, 11, "#fff", 600)); x += w + 10
    write("stats.svg", s)


# ───────────────────────── contribution snake ─────────────────────────
def plan_snake(food, nc, nr=7):
    """Route that eats brightest (most active) days first, then dimmer. Dijkstra on the 7×weeks grid; lower-level food is avoided."""
    rem, cur = dict(food), (0, 3); path = [cur]; eat = {}
    if cur in rem: eat[cur] = 0; del rem[cur]
    while rem:
        top = max(rem.values()); tg = {k for k, v in rem.items() if v == top}; pen = set(rem) - tg
        dist, prev, pq = {cur: 0}, {}, [(0, cur)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e9): continue
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                v = (u[0] + dc, u[1] + dr)
                if not (0 <= v[0] < nc and 0 <= v[1] < nr): continue
                nd = d + 1 + (7 if v in pen else 0)
                if nd < dist.get(v, 1e9): dist[v], prev[v] = nd, u; heapq.heappush(pq, (nd, v))
        t = min(tg, key=lambda k: dist.get(k, 1e9)); route = [t]
        while route[-1] != cur: route.append(prev[route[-1]])
        for cell in route[-2::-1]:
            path.append(cell)
            if cell in rem: eat[cell] = len(path) - 1; del rem[cell]
        cur = t
    return path, eat


def snake_card(gh, cur, best):
    days = gh["days"]; P, C, x0, y0 = 15, 12, 44, 100; nc = max(d["wk"] for d in days) + 1; W = x0 + nc * P + 44; H = 372; s = Svg(W, H)
    s.panel("CONTRIBUTION ACTIVITY", f'{n(gh["total"])} contributions · last 12 months · live')
    cell = {(d["wk"], d["row"]): d for d in days}; food = {k: d["lv"] for k, d in cell.items() if d["lv"] > 0}; labels, lm = [], None
    for d in sorted(days, key=lambda z: (z["wk"], z["row"])):
        m = int(d["d"][5:7])
        if d["row"] == 0 and m != lm: labels.append((d["wk"], dt.date.fromisoformat(d["d"]).strftime("%b").upper())); lm = m
    if len(labels) > 1 and labels[1][0] - labels[0][0] < 3: labels.pop(0)
    for wk, m in labels: s.add(T(x0 + wk * P, y0 - 10, m, 9, MUTED, 600, ls=1.2))
    for r, t in ((1, "MON"), (3, "WED"), (5, "FRI")): s.add(T(x0 - 8, y0 + r * P + 9, t, 8, MUTED, 600, "end", 1))
    path, eat = plan_snake(food, nc) if food else ([(0, 3)], {})
    L = 7; lead = [(c, path[0][1]) for c in range(-L - 1, path[0][0])]; exitp = [(c, path[-1][1]) for c in range(path[-1][0] + 1, nc + L + 1)]
    full = lead + path + exitp; off = len(lead); Nn = len(full) - 1; st = max(0.04, min(0.16, 34 / max(Nn, 1))); pause = round(4 / st); TT = (Nn + L + pause) * st
    for (c, r), d in cell.items():
        rx, ry = x0 + c * P, y0 + r * P; lv = d["lv"]; tip = f'{d["d"]} · {d["c"]} contribution{"s" if d["c"] != 1 else ""}'
        if (c, r) in eat:
            te = (eat[(c, r)] + off) * st; a, b = te / TT, (te + .25) / TT
            s.add(f'<rect x="{rx}" y="{ry}" width="{C}" height="{C}" rx="3.5" fill="{HEAT[lv]}"{" filter=\"url(#glow)\"" if lv >= 3 else ""}><title>{tip}</title>'
                  f'<animate attributeName="opacity" values="1;1;.12;.12" keyTimes="0;{a:.5f};{b:.5f};1" dur="{TT:.2f}s" repeatCount="indefinite"/></rect>')
        else: s.add(f'<rect x="{rx}" y="{ry}" width="{C}" height="{C}" rx="3.5" fill="{HEAT[lv]}"><title>{tip}</title></rect>')
    px = lambda c: x0 + c * P + C / 2; py = lambda r: y0 + r * P + C / 2; d, last = f"M{px(full[0][0])} {py(full[0][1])}", full[0]
    for cc in full[1:]:
        dx, dy = (cc[0] - last[0]) * P, (cc[1] - last[1]) * P; d += (f"h{dx}" if dx else f"v{dy}"); last = cc
    s.add(f'<clipPath id="gc"><rect x="{x0-6}" y="{y0-4}" width="{nc*P+8}" height="{7*P+6}"/></clipPath><g clip-path="url(#gc)">')
    for k in range(L - 1, -1, -1):
        sz = 12 - k * .55; col = mix(CYAN, VIOLET, k / (L - 1)); a, b = k * st / TT, (k + Nn) * st / TT
        extra = f'<circle cx="2.5" cy="-2.6" r="1.5" fill="#fff"/><circle cx="2.5" cy="2.6" r="1.5" fill="#fff"/><circle cx="3" cy="-2.6" r=".7" fill="#0B1020"/><circle cx="3" cy="2.6" r=".7" fill="#0B1020"/>' if k == 0 else ""
        s.add(f'<g{" filter=\"url(#glow)\"" if k == 0 else ""}><rect x="{-sz/2:.2f}" y="{-sz/2:.2f}" width="{sz:.2f}" height="{sz:.2f}" rx="{3.5 if k else 4.5}" fill="{col}"/>{extra}'
              f'<animateMotion path="{d}" dur="{TT:.2f}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;0;1;1" keyTimes="0;{a:.5f};{b:.5f};1" rotate="0"/></g>')
    s.add("</g>"); ly = y0 + 7 * P + 18
    s.add(T(x0, ly + 4, "Snake eats the most active days first, then dimmer ones", 10, MUTED, 500), T(W - 44 - 5 * 17 - 56, ly + 4, "less", 9.5, MUTED, 500, "end"))
    for i, col in enumerate(HEAT): s.add(f'<rect x="{W-44-5*17-48+i*17}" y="{ly-6}" width="12" height="12" rx="3.5" fill="{col}"/>')
    s.add(T(W - 44, ly + 4, "more", 9.5, MUTED, 500, "end"))
    act = [x for x in days if x["c"]]; bd = max(days, key=lambda z: z["c"]); tl = [("TOTAL", n(gh["total"]), "last 12 months", "#10B981", "#064E3B"), ("CURRENT STREAK", f"{cur} d", f"longest {best} d", "#F97316", "#7C2D12"),
                                                                                      ("ACTIVE DAYS", n(len(act)), f"of {len(days)} days", "#3B82F6", "#1E3A8A"), ("BEST DAY", n(bd["c"]), bd["d"] if bd["c"] else "—", "#8B5CF6", "#3B1D7A")]
    tw = (W - 80 - 3 * 14) / 4
    for i, (lab, val, sub, c1, c2) in enumerate(tl):
        x, y = 40 + i * (tw + 14), ly + 28; s.tile(x, y, tw, 66, c1, c2, r=16, depth=4)
        s.add(T(x + 16, y + 21, lab, 9.5, "#fff", 700, ls=1.5, extra=' fill-opacity=".85"'), T(x + 16, y + 47, val, 24, "#fff", 800), T(x + tw - 14, y + 47, sub, 10, "#fff", 400, "end", extra=' fill-opacity=".8"'))
    s.h = ly + 28 + 66 + 26; write("snake.svg", s)


# ───────────────────────── leetcode ─────────────────────────
def leetcode_card(lc):
    W = 920
    if lc is None:
        s = Svg(W, 250); s.panel("ALGORITHM GALAXY", "leetcode.com"); s.add(T(W / 2, 135, "LeetCode data unavailable right now", 16, TEXT, 700, "middle"), T(W / 2, 160, "it refreshes automatically on the next run", 11, MUTED, 400, "middle")); return write("leetcode.svg", s)
    s = Svg(W, 496); s.panel("ALGORITHM GALAXY", f"leetcode.com/u/{LC_USER} · live"); col = {"Easy": ("#10B981", "#064E3B"), "Medium": ("#F59E0B", "#78350F"), "Hard": ("#EC4899", "#6B1245")}
    S, Tt = lc["solved"], lc["total"]; tot = sum(S.values()); cx, cy = 190, 236
    s.defs.append(f'<radialGradient id="sun"><stop offset="0" stop-color="{AMBER}" stop-opacity=".55"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient>')
    s.add(T(40, 90, "DIFFICULTY ORBITS", 9.5, MUTED, 700, ls=1.6), f'<circle cx="{cx}" cy="{cy}" r="54" fill="url(#sun)"><animate attributeName="opacity" values=".6;1;.6" dur="4s" repeatCount="indefinite"/></circle>')
    mx = max(max(S.values()), 1)
    for k, r, dur, a0 in (("Easy", 62, 14, 20), ("Medium", 92, 22, 140), ("Hard", 122, 34, 250)):
        C = 2 * math.pi * r; arc = max(C * S[k] / max(Tt[k], 1), 8 if S[k] else 0)
        s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{STROKE}" stroke-dasharray="2 6"/>')
        if S[k]: s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col[k][0]}" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="{arc:.1f} {C:.1f}" transform="rotate(-90 {cx} {cy})"/>')
        s.add(f'<g><animateTransform attributeName="transform" type="rotate" from="{a0} {cx} {cy}" to="{a0+360} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/><circle cx="{cx+r}" cy="{cy}" r="{4+5*math.sqrt(S[k]/mx):.1f}" fill="{col[k][0]}" filter="url(#glow)"/></g>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="34" fill="{BG}" stroke="{AMBER}" stroke-opacity=".7" stroke-width="1.5"/>', T(cx, cy + 6, str(tot), 22, "#fff", 800, "middle"), T(cx, cy + 20, "SOLVED", 7.5, MUTED, 700, "middle", 1.4))
    x = 40
    for k in ("Easy", "Medium", "Hard"): x += s.chip(x, 392, f"{k[0]}  {S[k]}/{n(Tt[k])}", *col[k], h=26, sz=10.5, px=11) + 8
    rcx, rcy, R = 520, 236, 82; s.add(T(335, 90, "TOPIC RADAR", 9.5, MUTED, 700, ls=1.6)); tags = lc.get("tags") or []
    if len(tags) >= 3:
        k = len(tags); m2 = max(v for _, v in tags); ang = lambda i: -math.pi / 2 + 2 * math.pi * i / k
        for f in (.33, .66, 1): s.add(f'<polygon points="{" ".join(f"{rcx+R*f*math.cos(ang(i)):.1f},{rcy+R*f*math.sin(ang(i)):.1f}" for i in range(k))}" fill="none" stroke="{STROKE}"/>')
        for i in range(k): s.add(f'<line x1="{rcx}" y1="{rcy}" x2="{rcx+R*math.cos(ang(i)):.1f}" y2="{rcy+R*math.sin(ang(i)):.1f}" stroke="{STROKE}"/>')
        s.add(f'<polygon points="{" ".join(f"{rcx+R*(v/m2)*math.cos(ang(i)):.1f},{rcy+R*(v/m2)*math.sin(ang(i)):.1f}" for i, (_, v) in enumerate(tags))}" fill="{CYAN}" fill-opacity=".22" stroke="{CYAN}" stroke-width="2" stroke-linejoin="round"/>')
        for i, (nm, v) in enumerate(tags):
            a = ang(i); lx, ly2 = rcx + (R + 14) * math.cos(a), rcy + (R + 14) * math.sin(a); an = "middle" if abs(math.cos(a)) < .2 else ("start" if math.cos(a) > 0 else "end"); up = math.sin(a) < -.2
            s.add(f'<circle cx="{rcx+R*(v/m2)*math.cos(a):.1f}" cy="{rcy+R*(v/m2)*math.sin(a):.1f}" r="3.5" fill="{AMBER}" filter="url(#glow)"/>', T(f"{lx:.1f}", f"{ly2+(-2 if up else 4):.1f}", nm[:12], 10, TEXT, 600, an), T(f"{lx:.1f}", f"{ly2+(10 if up else 16):.1f}", str(v), 9, CYAN, 700, an))
    else: s.add(T(rcx, rcy, "topic data appears after a few solved problems", 11, MUTED, 400, "middle"))
    its = [("GLOBAL RANK", f'#{n(lc["rank"])}' if lc["rank"] else "—", "#06B6D4", "#0B4A5E"), ("CONTEST RATING", str(lc["rating"]) if lc["rating"] else "unrated", "#8B5CF6", "#3B1D7A"),
           ("STREAK", f'{lc["streak"]} d' if lc["streak"] is not None else "—", "#F97316", "#7C2D12"), ("ACTIVE DAYS", str(lc["active"]) if lc["active"] is not None else "—", "#10B981", "#064E3B")]
    for i, (lab, val, c1, c2) in enumerate(its):
        y = 76 + i * 76; s.tile(730, y, 150, 60, c1, c2, r=16, depth=4); s.add(T(746, y + 22, lab, 9, "#fff", 700, ls=1.4, extra=' fill-opacity=".85"'), T(746, y + 47, val, 19, "#fff", 800))
    s.add(f'<line x1="40" x2="880" y1="436" y2="436" stroke="{STROKE}"/>', T(40, 456, "SUBMISSION PULSE · 52 WEEKS", 9.5, MUTED, 700, ls=1.6)); now = dt.datetime.now(dt.timezone.utc).timestamp(); wk = [0] * 52
    for ts, c in (lc.get("calendar") or {}).items():
        w = int((now - int(ts)) // 604800)
        if 0 <= w < 52: wk[51 - w] += c
    m3 = max(wk)
    for i, v in enumerate(wk) if m3 else []: hh = max(2, 24 * v / m3); s.add(f'<rect x="{300+i*11.1:.1f}" y="{480-hh:.1f}" width="7" height="{hh:.1f}" rx="2.5" fill="{AMBER if v == m3 else (CYAN if v else STROKE)}"/>')
    if not m3: s.add(T(300, 474, "no recent submissions", 10.5, MUTED))
    write("leetcode.svg", s)


# ───────────────────────── projects, focus, stack, footer ─────────────────────────
def ago(d): return "today" if d <= 0 else ("yesterday" if d == 1 else f"{d}d ago" if d < 60 else f"{d//30}mo ago")


def projects(gh):
    for i, (title, sub, desc, chips, c1, c2, repo) in enumerate(PROJECTS, 1):
        s = Svg(500, 352); x, y, w, h = 10, 8, 480, 316; s.tile(x, y, w, h, c1, c2, r=26, depth=8)
        s.add(f'<circle cx="{x+w-70}" cy="{y+60}" r="90" fill="#fff" fill-opacity=".05"/><circle cx="{x+w-30}" cy="{y+20}" r="60" fill="#fff" fill-opacity=".05"/>', T(x + 28, y + 50, title, 22 if len(title) < 20 else 17.5, "#fff", 800), T(x + 28, y + 72, sub, 12, "#fff", 500, extra=' fill-opacity=".9"'))
        for j, ln in enumerate(textwrap.wrap(desc, 62)[:3]): s.add(T(x + 28, y + 106 + j * 19, ln, 12.5, "#fff", 400, extra=' fill-opacity=".92"'))
        cx_ = x + 28
        for c in chips: cx_ += s.chip(cx_, y + 176, c, mix(c1, "#ffffff", .22), mix(c2, "#000000", .25), h=26, sz=10.5, px=12) + 8
        info = repo and gh["repo"].get(repo)
        if info:
            st, fk, lang, lc_, d = info; mx_ = x + 28; mc1, mc2 = mix(c1, "#000000", .35), mix(c2, "#000000", .45)
            mx_ += s.chip(mx_, y + 218, f"★ {st}", mc1, mc2, h=24, sz=10.5, px=11) + 7
            mx_ += s.chip(mx_, y + 218, f"{fk} forks", mc1, mc2, h=24, sz=10.5, px=11) + 7
            if lang: mx_ += s.chip(mx_, y + 218, lang, mc1, mc2, h=24, sz=10.5, px=11, dot=lc_ or "#8EA0C8") + 7
            s.add(T(mx_ + 2, y + 234, f"updated {ago(d)}", 10.5, "#fff", 500, extra=' fill-opacity=".85"'))
        by = y + h - 56; bw = 200 if repo else 210; s.tile(x + 28, by, bw, 40, "#FFFFFF", "#D6DCEE", r=20, depth=4, gloss=False)
        s.add(T(x + 28 + bw / 2, by + 25, "Explore repository  →" if repo else "Repository coming soon", 12.5, mix(c2, "#000000", .2) if repo else "#4B5675", 800, "middle"))
        s.shine(x, y, w, h, 26, i * .7, 6); write(f"proj-{i}.svg", s)


def focus():
    s = Svg(920, 372)
    for i, (t, d, g, c1, c2) in enumerate(FOCUS):
        x, y = 12 + (i % 2) * 456, 8 + (i // 2) * 180; s.tile(x, y, 440, 160, c1, c2, r=26, depth=8)
        s.add(f'<circle cx="{x+68}" cy="{y+80}" r="38" fill="#000" fill-opacity=".28" stroke="#fff" stroke-opacity=".5"/><circle cx="{x+68}" cy="{y+80}" r="46" fill="none" stroke="#fff" stroke-opacity=".3" stroke-dasharray="3 7"><animateTransform attributeName="transform" type="rotate" from="0 {x+68} {y+80}" to="360 {x+68} {y+80}" dur="{14+i*3}s" repeatCount="indefinite"/></circle>',
              T(x + 68, y + 88, g, 20 if len(g) < 4 else 17, "#fff", 800, "middle"), T(x + 134, y + 64, t, 19, "#fff", 800))
        for j, ln in enumerate(textwrap.wrap(d, 34)[:3]): s.add(T(x + 134, y + 90 + j * 20, ln, 12.5, "#fff", 400, extra=' fill-opacity=".92"'))
        s.shine(x, y, 440, 160, 26, i * .9, 6.5)
    write("focus.svg", s)


def stack():
    s = Svg(920, 0); y = 20
    for lab, c, items in STACK:
        lw = est(lab, 11.5, True) + 36; s.chip((920 - lw) / 2, y, lab, c, mix(c, "#000000", .6), h=30, sz=11.5, px=18); y += 50
        ws = [est(nm, 12.5, True) + 36 for nm, _ in items]; x = (920 - sum(ws) - 10 * (len(ws) - 1)) / 2
        for (nm, col), w in zip(items, ws):
            ink = "#111" if col.upper() == "#F7DF1E" else "#fff"; s.chip(x, y, nm, mix(col, "#ffffff", .12), mix(col, "#000000", .45), ink=ink, h=34, sz=12.5, px=18); x += w + 10
        y += 62
    s.h = y + 6; write("stack.svg", s)


def footer(gh, lc, cur):
    W, H = 920, 176; s = Svg(W, H); rnd = random.Random(5); i = s.uid()
    s.defs.append(f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E1530"/><stop offset="1" stop-color="{BG}"/></linearGradient><clipPath id="fc"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    s.add(f'<g clip-path="url(#fc)"><rect width="{W}" height="{H}" fill="url(#{i})"/>')
    for _ in range(30): s.add(f'<circle cx="{rnd.randint(10,W-10)}" cy="{rnd.randint(8,64)}" r="{rnd.choice((1,1.4,1.8))}" fill="{TEXT}"><animate attributeName="opacity" values=".1;.9;.1" dur="{rnd.uniform(2,5):.1f}s" begin="-{rnd.uniform(0,4):.1f}s" repeatCount="indefinite"/></circle>')
    for k in range(7): s.add(f'<rect x="{W/2-36+k*11}" y="30" width="6" height="16" rx="3" fill="{CYAN}"><animate attributeName="height" values="4;20;6;15;4" dur="{.9+k*.16:.2f}s" repeatCount="indefinite"/><animate attributeName="y" values="46;30;44;35;46" dur="{.9+k*.16:.2f}s" repeatCount="indefinite"/></rect>')
    s.add(T(W / 2, 22, "LIVE", 10.5, CYAN, 800, "middle", 3))
    for amp, per, y0, c, op, dur in ((16, 250, 76, CYAN, .30, 9), (12, 200, 88, VIOLET, .30, 12), (9, 160, 100, PINK, .32, 7)):
        pts = " L".join(f"{x},{y0 + amp * math.sin(2 * math.pi * x / per):.1f}" for x in range(0, W + per * 2 + 1, 10))
        s.add(f'<path d="M{pts} L{W+per*2},{H} L0,{H} Z" fill="{c}" fill-opacity="{op}"><animateTransform attributeName="transform" type="translate" from="0 0" to="-{per} 0" dur="{dur}s" repeatCount="indefinite"/></path>')
    bits = [f"commits {n(gh['commits'])}", f"streak {cur}d", f"contributions {n(gh['total'])}", f"repos {gh['repos']}", f"followers {gh['followers']}"] + ([f"leetcode solved {sum(lc['solved'].values())}"] if lc else [])
    tk = "   ◆   ".join(bits) + "   ◆   "; tw = len(tk) * 7.2
    s.add(f'<rect y="{H-34}" width="{W}" height="34" fill="{BG}"/><line x1="0" x2="{W}" y1="{H-34}" y2="{H-34}" stroke="{STROKE}"/><circle cx="24" cy="{H-17}" r="4" fill="{GREEN}"><animate attributeName="opacity" values="1;.2;1" dur="1.5s" repeatCount="indefinite"/></circle>',
          T(36, H - 13, f"synced {dt.date.today().isoformat()}", 11, MUTED), f'<clipPath id="tk"><rect x="250" y="{H-34}" width="{W-270}" height="34"/></clipPath><g clip-path="url(#tk)"><g><animateTransform attributeName="transform" type="translate" from="0 0" to="-{tw:.1f} 0" dur="{max(14, tw/45):.0f}s" repeatCount="indefinite"/>'
          + "".join(f'<text x="{260+k*tw:.1f}" y="{H-13}" font-size="12" fill="{TEXT}" textLength="{tw:.1f}" lengthAdjust="spacing" xml:space="preserve">{esc(tk)}</text>' for k in range(3)) + "</g></g></g>", f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="21.5" fill="none" stroke="{STROKE}"/>')
    write("footer.svg", s)


# ───────────────────────── main ─────────────────────────
if __name__ == "__main__":
    print(f"Generating live cards for @{USER}{' (demo data)' if DEMO else ''}")
    gh = load_github(); cur, best = streaks(gh["days"]); lc = load_leetcode()
    if lc is None and (OUT / "leetcode.svg").exists(): print("  leetcode: keeping previous card")
    else: leetcode_card(lc)
    hero(gh, lc, cur)
    for nm, lab, sub, c1, c2, ic, ink, dl in (("btn-explore.svg", "EXPLORE MY WORK", "All repositories", "#F97316", "#9A1F4B", "gh", "#fff", 0), ("btn-connect.svg", "CONNECT", "Let's talk on LinkedIn", "#0A66C2", "#0B2A57", "in", "#fff", .6),
                                              ("btn-problem.svg", "PROBLEM SOLVING", f"LeetCode · {LC_USER}", "#FFA116", "#B45309", "lc", "#1A1200", 1.2)): big_button(nm, lab, sub, c1, c2, ic, ink, dl)
    nav_chips(); live_row(gh, lc, cur); flow(); divider(); dashboard(gh, cur, best); snake_card(gh, cur, best); projects(gh); focus(); stack(); footer(gh, lc, cur)
    print("done")
