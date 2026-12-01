# -*- coding: utf-8 -*-
"""Generate assets/telemetry.svg (+ dark) from the GitHub GraphQL API.

Replaces the third-party github-readme-stats / activity-graph cards, whose
public Vercel deployments are paused. Run locally with a token in
GITHUB_TOKEN (or GH_TOKEN), or from .github/workflows/telemetry.yml.
"""
import os, sys, json, html, datetime as dt, urllib.request

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = os.environ.get("TELEMETRY_USER", "Dr-Zero69")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
LIGHT = {"bone": "#2B2B2B", "muted": "#7A7A7A", "dim": "#A3A3A3", "rule": "#C8C8C8", "ghost": "#D9D9D9", "accent": "#1F6F5F"}
DARK = {"bone": "#E6E6E6", "muted": "#8A8A8A", "dim": "#6A6A6A", "rule": "#3A3A3A", "ghost": "#262626", "accent": "#6FCFB5"}
MONO = '.mono{font-family:ui-monospace,"SFMono-Regular","SF Mono",Menlo,Consolas,"Liberation Mono",monospace;}'
ANIM = ('.rise{opacity:0;animation:rise .7s cubic-bezier(.2,.7,.2,1) forwards;}@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}'
        '.draw{stroke-dasharray:2000;stroke-dashoffset:2000;animation:draw 1.6s cubic-bezier(.6,0,.2,1) forwards;}@keyframes draw{to{stroke-dashoffset:0}}'
        '.fade{opacity:0;animation:fade .9s ease forwards;}@keyframes fade{to{opacity:1}}'
        '.grow{transform:scaleX(0);transform-origin:left;animation:grow 1s cubic-bezier(.2,.7,.2,1) forwards;}@keyframes grow{to{transform:scaleX(1)}}'
        + "".join(f".a{i}{{animation-delay:{0.1*i:.2f}s}}" for i in range(1, 13)) +
        '@media (prefers-reduced-motion:reduce){.rise,.draw,.fade,.grow{animation:none}.draw{stroke-dashoffset:0}.rise,.fade{opacity:1}.grow{transform:none}}')
E = html.escape
if os.environ.get("NOANIM"): ANIM = ""
W = 1000

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    totalRepositoryContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
  pullRequests{totalCount} issues{totalCount}
  repositories(first:100, ownerAffiliations:OWNER, isFork:false){ totalCount
    nodes{ name stargazerCount languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{name} } } } } } }
"""


def fetch():
    if not TOKEN:
        sys.exit("telemetry.py: set GITHUB_TOKEN (or GH_TOKEN)")
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                                          "User-Agent": "profile-telemetry"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit("GraphQL errors: " + json.dumps(data["errors"]))
    return data["data"]["user"]


def T(x, y, s, size=15, fill="bone", cls="", anchor=None, ls=None, weight=None):
    size = size + 1
    a = f' text-anchor="{anchor}"' if anchor else ""
    l = f' letter-spacing="{ls}"' if ls is not None else ""
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text class="mono {cls}" x="{x}" y="{y}" font-size="{size}" fill="var(--{fill})"{a}{l}{w}>{E(s)}</text>'


def build(u):
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    total = cal["totalContributions"]
    commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
    repos = u["repositories"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    year = dt.date.today().year

    # ---- languages: share of owned, non-fork repos that use each language
    # (bytes would let notebook outputs swamp everything else)
    langs = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + 1
    top = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))[:6]
    lsum = repos or 1

    # ---- stats card (left column)
    stats = [("CONTRIBUTIONS", f"{total:,}", "last 12 months"), ("COMMITS", f"{commits:,}", f"{year}, incl. private"),
             ("PULL REQUESTS", f"{u['pullRequests']['totalCount']:,}", "all time"), ("ISSUES", f"{u['issues']['totalCount']:,}", "all time"),
             ("REPOSITORIES", f"{repos:,}", "owned, non-fork"), ("STARS", f"{stars:,}", "received")]
    b = T(48, 30, "GITHUB STATISTICS", 11, "accent", "fade a1", ls=3)
    b += T(470, 30, f"@{USER}", 11, "muted", "fade a1", anchor="end", ls=1)
    for i, (k, v, n) in enumerate(stats):
        y = 68 + 34 * i
        b += (T(48, y, k, 11, "muted", f"rise a{i+2}", ls=2) + T(300, y, v, 17, "bone", f"rise a{i+2}", anchor="end", weight=700)
              + T(470, y, n, 10, "dim", f"rise a{i+2}", anchor="end"))
        b += f'<line class="rise a{i+2}" x1="48" y1="{y+11}" x2="470" y2="{y+11}" stroke="var(--rule)" stroke-width="1" opacity=".6"/>'

    # ---- languages (right column)
    b += T(530, 30, "LANGUAGES", 11, "accent", "fade a1", ls=3)
    b += T(952, 30, "share of owned repos", 11, "muted", "fade a1", anchor="end", ls=1)
    for i, (name, size) in enumerate(top):
        y = 68 + 34 * i
        pct = 100.0 * size / lsum
        b += T(530, y, name.upper(), 11, "muted", f"rise a{i+2}", ls=2) + T(952, y, f"{pct:.1f}%", 12, "bone", f"rise a{i+2}", anchor="end")
        b += f'<rect x="530" y="{y+6}" width="422" height="2" fill="var(--rule)" opacity=".6"/>'
        b += f'<rect class="grow a{i+3}" x="530" y="{y+6}" width="{422*pct/100:.1f}" height="2" fill="var(--accent)"/>'

    # ---- activity graph: last 31 days, line + area + points
    top_y = 68 + 34 * 6 + 24
    b += f'<line class="draw" x1="48" y1="{top_y-14}" x2="952" y2="{top_y-14}" stroke="var(--rule)" stroke-width="1"/>'
    b += T(48, top_y + 10, "CONTRIBUTION ACTIVITY", 11, "accent", "fade a3", ls=3)
    last = days[-31:]
    b += T(952, top_y + 10, f"{last[0]['date']}  →  {last[-1]['date']}", 11, "muted", "fade a3", anchor="end", ls=1)
    gx0, gx1, gy0, gy1 = 48, 952, top_y + 28, top_y + 148
    mx = max([d["contributionCount"] for d in last] + [1])
    mx = ((mx + 3) // 4) * 4  # integer ticks at quarters
    pts = []
    for i, d in enumerate(last):
        x = gx0 + (gx1 - gx0) * i / (len(last) - 1)
        y = gy1 - (gy1 - gy0) * d["contributionCount"] / mx
        pts.append((x, y, d))
    for g in range(5):
        y = gy0 + (gy1 - gy0) * g / 4
        b += f'<line x1="{gx0}" y1="{y:.1f}" x2="{gx1}" y2="{y:.1f}" stroke="var(--rule)" stroke-width="1" opacity=".35"/>'
        b += T(gx0 - 8, y + 4, f"{mx * (4 - g) // 4}", 10, "dim", "fade a4", anchor="end")
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)
    area = f"{gx0},{gy1} {line} {gx1},{gy1}"
    b += f'<polygon class="fade a5" points="{area}" fill="var(--accent)" opacity=".10"/>'
    b += f'<polyline class="draw a4" points="{line}" stroke="var(--accent)" stroke-width="1.5" fill="none" stroke-linejoin="round"/>'
    for i, (x, y, d) in enumerate(pts):
        if d["contributionCount"] > 0:
            b += f'<circle class="fade a6" cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="var(--accent)"/>'
        if i % 5 == 0 or i == len(pts) - 1:
            b += T(x, gy1 + 18, d["date"][5:], 10, "muted", "fade a5", anchor="middle")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    h = gy1 + 46
    b += T(952, h - 8, f"updated {stamp} · source: GitHub GraphQL API", 10, "dim", "fade a6", anchor="end", ls=1)
    return b, h


def write(body, h):
    label = f"GitHub telemetry for {USER}: statistics, languages, contribution activity"
    for folder, pal in (("", LIGHT), ("dark", DARK)):
        root = ":root{" + ";".join(f"--{k}:{v}" for k, v in pal.items()) + "}"
        doc = (f'<svg viewBox="0 0 {W} {h}" width="{W}" height="{h}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{E(label)}">'
               f'<style>{root}{MONO}{ANIM}</style>{body}</svg>')
        d = os.path.join(OUT, "assets", folder); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "telemetry.svg"), "w", encoding="utf-8") as f:
            f.write(doc)


if __name__ == "__main__":
    body, h = build(fetch())
    write(body, h)
    print("written assets/telemetry.svg and assets/dark/telemetry.svg")
