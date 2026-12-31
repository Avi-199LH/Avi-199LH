"""Redraw the profile card and project list from live GitHub data.

GitHub runs this automatically (see .github/workflows/update-profile.yml).
To change what the card says about you, edit ABOUT below. The numbers, the
language bar and the project list are filled in from GitHub.
"""

import json
import os
import re
import urllib.request
from html import escape

USER = "Avi-199LH"

# ---- Edit this part -------------------------------------------------------
ABOUT = [
    ("Studying", "B.Tech Biotechnology, 2nd year"),
    ("Focus", "Bioinformatics, practical tools"),
    ("Building", "Budget Tracking app, BioRoute"),
    None,  # a blank line
    ("Languages", "C, C++, Python, R, SQL"),
    ("Tools", "Azure, Git, Arduino, Raspberry Pi"),
    ("Editors", "VS Code, CLion, PyCharm"),
    ("OS", "Windows 11, Fedora, Android 14"),
    None,
    ("Gaming", "FC 25, Assetto Corsa Competizione"),
    ("Hardware", "Arduino, Raspberry Pi, repairs"),
    ("Sports", "Swimming, badminton, football"),
    None,
    ("LinkedIn", "in/avinash-pandey-95b8b4372"),
]

# Used when a repository has no description on GitHub.
DESCRIPTIONS = {
    "omics-structure-platform": "Name a substrate and a product, get the pathway, the enzymes and the map",
    "Sterilization_Defense": "A tower-defense game about microbes and sterilization",
}
# ---------------------------------------------------------------------------

THEMES = {
    "dark_mode.svg": dict(bg="#0d1117", panel="#161b22", line="#30363d", text="#f0f6fc",
                          muted="#8b949e", label="#ffa657", value="#a5d6ff", accent="#3fb950"),
    "light_mode.svg": dict(bg="#ffffff", panel="#f6f8fa", line="#d0d7de", text="#1f2328",
                           muted="#59636e", label="#953800", value="#0a3069", accent="#1a7f37"),
}
COLOURS = ["#3fb950", "#58a6ff", "#d2a8ff", "#f78166", "#e3b341"]


def api(path, body=None):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "User-Agent": "profile-card",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def collect():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while batch := api(f"/users/{USER}/repos?per_page=100&page={page}"):
        repos += [r for r in batch if not r["private"]]
        page += 1

    languages = {}
    for repo in repos:
        if not repo["fork"]:
            for name, size in api(f"/repos/{USER}/{repo['name']}/languages").items():
                languages[name] = languages.get(name, 0) + size

    query = ("query($login:String!){user(login:$login){contributionsCollection"
             "{contributionCalendar{totalContributions}}}}")
    answer = api("/graphql", {"query": query, "variables": {"login": USER}})
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]

    return {
        "repos": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "followers": user["followers"],
        "contributions": calendar["totalContributions"],
        "since": user["created_at"][:4],
        "languages": languages,
        "projects": [
            {"name": r["name"], "url": r["html_url"], "description": r["description"],
             "fork": r["fork"], "created": r["created_at"]}
            for r in repos if r["name"] != USER
        ],
    }


def newest_first(projects):
    """Your own work first, newest at the top; forks at the end."""
    by_date = sorted(projects, key=lambda p: p["created"], reverse=True)
    return sorted(by_date, key=lambda p: p["fork"])


def shorten(text, limit):
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def draw(data, c):
    out = []

    def text(x, y, value, colour, size=15, extra=""):
        out.append(f'<text x="{x}" y="{y}" fill="{c[colour]}" font-size="{size}" {extra}>'
                   f"{escape(str(value))}</text>")

    def panel(x, y, w, h):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
                   f'fill="{c["panel"]}" stroke="{c["line"]}"/>')

    # Window bar
    for i, colour in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        out.append(f'<circle cx="{34 + i * 22}" cy="30" r="6.5" fill="{colour}"/>')
    text(112, 35, "avinash@pandey", "accent", 16, 'font-weight="bold"')
    text(246, 35, "~ biotech + bioinformatics", "muted", 15)
    out.append(f'<line x1="1" y1="56" x2="999" y2="56" stroke="{c["line"]}"/>')

    # Left: about
    y = 100
    for row in ABOUT:
        if row is None:
            y += 16
            continue
        label, value = row
        text(28, y, label, "label")
        text(136, y, "." * 9, "muted")
        text(222, y, shorten(value, 38), "value")
        y += 30

    # Right: live numbers
    tiles = [("Repositories", data["repos"]), ("Stars", data["stars"]),
             ("Followers", data["followers"]), ("Contributions, 1 year", data["contributions"])]
    for i, (label, number) in enumerate(tiles):
        x, top = 588 + (i % 2) * 196, 76 + (i // 2) * 88
        panel(x, top, 184, 76)
        text(x + 16, top + 36, f"{number:,}", "text", 26, 'font-weight="bold"')
        text(x + 16, top + 60, label, "muted", 12.5)

    # Right: languages
    panel(588, 252, 380, 118)
    text(604, 278, "Languages in my repositories", "text", 14, 'font-weight="bold"')
    total = sum(data["languages"].values())
    top_languages = sorted(data["languages"].items(), key=lambda kv: -kv[1])[:5]
    top_languages = [(name, size) for name, size in top_languages if size >= total * 0.01]
    if total:
        x = 604.0
        for i, (name, size) in enumerate(top_languages):
            width = 348 * size / total
            out.append(f'<rect x="{x:.1f}" y="292" width="{width:.1f}" height="9" '
                       f'fill="{COLOURS[i]}"/>')
            x += width
            lx, ly = 604 + (i % 3) * 118, 326 + (i // 3) * 24
            out.append(f'<circle cx="{lx + 4}" cy="{ly - 4}" r="4.5" fill="{COLOURS[i]}"/>')
            text(lx + 14, ly, f"{shorten(name, 10)} {100 * size / total:.0f}%", "muted", 12)
    else:
        text(604, 316, "Counting...", "muted", 13)

    # Right: newest projects
    panel(588, 382, 380, 138)
    text(604, 408, "Newest projects", "text", 14, 'font-weight="bold"')
    for i, project in enumerate(newest_first(data["projects"])[:3]):
        text(604, 438 + i * 28, "›", "accent")
        text(622, 438 + i * 28, shorten(project["name"], 36), "value", 14)

    text(28, 556, f"On GitHub since {data['since']}  |  updates automatically", "muted", 13)

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="580" '
        'viewBox="0 0 1000 580" role="img" aria-label="Avinash Pandey, biotechnology student">\n'
        "<style>text{font-family:Consolas,'DejaVu Sans Mono','Courier New',monospace;"
        "white-space:pre}</style>\n"
        f'<rect x="0.5" y="0.5" width="999" height="579" rx="14" fill="{c["bg"]}" '
        f'stroke="{c["line"]}"/>\n' + "\n".join(out) + "\n</svg>\n"
    )


def project_list(projects):
    lines = []
    for p in newest_first(projects):
        about = " ".join((p["description"] or DESCRIPTIONS.get(p["name"], "")).split())
        about = re.sub(r"([\\`*_\[\]<>|])", r"\\\1", shorten(about, 110))
        line = f"- **[{p['name']}]({p['url']})**"
        line += " (fork)" if p["fork"] else ""
        lines.append(line + (f": {about}" if about else ""))
    return "\n".join(lines)


def write(data):
    for filename, colours in THEMES.items():
        with open(filename, "w", encoding="utf-8", newline="\n") as f:
            f.write(draw(data, colours))

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    start, end = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
    before, rest = readme.split(start)
    after = rest.split(end)[1]
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{before}{start}\n{project_list(data['projects'])}\n{end}{after}")


if __name__ == "__main__":
    write(collect())
