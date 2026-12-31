"""Redraw the profile card and project list from live GitHub data.

GitHub runs this automatically (see .github/workflows/update-profile.yml).
To change what the card says about you, edit ABOUT below. The numbers, the
language bar and the project list are filled in from GitHub.
"""

import json
import math
import random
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

# The line on the "Building in public" card. Change the words here.
QUOTE = "A ship in harbor is safe, but that is not what ships are built for."
QUOTE_BY = "John A. Shedd"
CARD_NOTE = "Built so the work, and what comes next, are easy to find."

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

    # The daily calendar as well as the total: the contribution grid needs
    # one number per day. REST has no contributions endpoint, so this is
    # GraphQL, which the Action's token can reach.
    query = ("query($login:String!){user(login:$login){contributionsCollection"
             "{contributionCalendar{totalContributions weeks{contributionDays"
             "{date contributionCount}}}}}}")
    answer = api("/graphql", {"query": query, "variables": {"login": USER}})
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [day["contributionCount"] for day in week["contributionDays"]]
        for week in calendar.get("weeks", [])
    ]

    return {
        "repos": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "galaxy": [
            {"name": r["name"], "stars": r["stargazers_count"],
             "language": r["language"], "fork": r["fork"]}
            for r in repos if r["name"] != USER
        ],
        "followers": user["followers"],
        "contributions": calendar["totalContributions"],
        "weeks": weeks,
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



# ---------------------------------------------------------------------------
# The "Building in public" card
# ---------------------------------------------------------------------------


def draw_stats(data, c):
    """The numbers GitHub knows about me, drawn here instead of fetched.

    This used to be three images from github-readme-stats and
    github-profile-trophy. They stopped loading and left three broken-image
    icons on the page, so the card draws its own numbers from the same API
    the rest of this file uses.
    """
    width, height = 960, 248
    out = []

    out.append(
        f'<text x="30" y="46" fill="{c["text"]}" font-size="22" '
        f'font-weight="bold">GitHub at a glance</text>'
    )
    out.append(f'<line x1="30" y1="64" x2="930" y2="64" stroke="{c["line"]}"/>')

    days = [count for week in data.get("weeks", []) for count in week]
    tiles = [
        (f"{data.get('contributions', 0):,}", "contributions this year"),
        (f"{sum(1 for count in days if count):,}", "days with a commit"),
        (f"{len(data.get('galaxy', [])):,}", "project repositories"),
        (f"{data.get('stars', 0):,}", "stars earned"),
        (f"{data.get('followers', 0):,}", "followers"),
    ]
    for index, (number, label) in enumerate(tiles):
        x = 30 + index * 180
        out.append(
            f'<rect x="{x}" y="80" width="170" height="78" rx="10" '
            f'fill="{c["panel"]}" stroke="{c["line"]}"/>'
        )
        out.append(
            f'<text x="{x + 85}" y="118" fill="{c["accent"]}" font-size="26" '
            f'font-weight="bold" text-anchor="middle">{number}</text>'
        )
        out.append(
            f'<text x="{x + 85}" y="140" fill="{c["muted"]}" font-size="10.5" '
            f'text-anchor="middle">{escape(label)}</text>'
        )

    # The language bar, in bytes of code, which is what the API reports.
    languages = sorted(data.get("languages", {}).items(), key=lambda kv: -kv[1])
    total = sum(size for _, size in languages)
    if total:
        top = languages[:5]
        rest = total - sum(size for _, size in top)
        slices = list(top) + ([("Other", rest)] if rest else [])
        tints = COLOURS[: len(top)] + [c["muted"]]

        out.append(
            f'<clipPath id="bar"><rect x="30" y="182" width="900" height="14" '
            f'rx="7"/></clipPath>'
        )
        x = 30.0
        for index, (_, size) in enumerate(slices):
            span = 900 * size / total
            out.append(
                f'<rect x="{x:.1f}" y="182" width="{span:.1f}" height="14" '
                f'fill="{tints[index]}" clip-path="url(#bar)"/>'
            )
            x += span

        x = 30.0
        for index, (name, size) in enumerate(slices):
            out.append(
                f'<circle cx="{x + 5:.1f}" cy="{218}" r="4.5" '
                f'fill="{tints[index]}"/>'
            )
            out.append(
                f'<text x="{x + 16:.1f}" y="222" fill="{c["muted"]}" '
                f'font-size="11.5">'
                f"{escape(shorten(name, 12))} {_percent(size, total)}</text>"
            )
            # 16 for the dot, the text itself, then a clear gap before the next.
            legend = f"{shorten(name, 12)} {_percent(size, total)}"
            x += 16 + len(legend) * 6.9 + 26

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="GitHub statistics for {escape(USER)}">\n'
        f'<style>text{{font-family:ui-monospace,"SFMono-Regular",Menlo,'
        f"monospace}}</style>\n"
        f'<rect width="{width}" height="{height}" rx="14" fill="{c["bg"]}" '
        f'stroke="{c["line"]}"/>\n' + "\n".join(out) + "\n</svg>\n"
    )


def wrap(text, limit):
    """Break text into lines of at most `limit` characters, on word bounds."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and len(candidate) > limit:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def draw_quote(data, c):
    """A quote, what the work is in, and a mosaic of the last year's commits.

    The mosaic is not decoration: every dot is one day, and its size is that
    day's contribution count. A drawing of nothing would be a lie on a page
    whose whole point is showing the work.
    """
    out = []
    days = [count for week in data.get("weeks", []) for count in week]
    busiest = max(days, default=0)

    top = sorted(data.get("languages", {}).items(), key=lambda kv: -kv[1])[:3]
    focus = " \u00b7 ".join(name for name, _ in top) or "code"

    out.append(
        f'<text x="30" y="46" fill="{c["text"]}" font-size="22" '
        f'font-weight="bold">Building in public</text>'
    )
    out.append(f'<line x1="30" y1="64" x2="930" y2="64" stroke="{c["line"]}"/>')
    # The quote is wider than the left column, so wrap it. SVG text does not
    # wrap on its own; left as one line it ran under the mosaic panel.
    for index, line in enumerate(wrap(QUOTE, 58)):
        out.append(
            f'<text x="30" y="{100 + index * 22}" fill="{c["text"]}" '
            f'font-size="15">{escape(line)}</text>'
        )
    out.append(
        f'<text x="30" y="150" fill="{c["muted"]}" font-size="12.5">'
        f"\u2014 {escape(QUOTE_BY)}</text>"
    )
    out.append(
        f'<text x="30" y="182" fill="{c["label"]}" font-size="14" '
        f'font-weight="bold">Focus:</text>'
    )
    out.append(
        f'<text x="92" y="182" fill="{c["value"]}" font-size="14">'
        f"{escape(focus)}</text>"
    )
    out.append(
        f'<text x="30" y="210" fill="{c["muted"]}" font-size="12.5">'
        f"{escape(CARD_NOTE)}</text>"
    )

    # The mosaic, on the right, with a divider.
    out.append(f'<line x1="600" y1="64" x2="600" y2="216" stroke="{c["line"]}"/>')
    out.append(
        f'<rect x="628" y="78" width="302" height="124" rx="8" '
        f'fill="{c["panel"]}" stroke="{c["line"]}"/>'
    )
    if busiest:
        for column, week in enumerate(data["weeks"][-52:]):
            for row, count in enumerate(week):
                if not count:
                    continue
                radius = 1.1 + 2.1 * (count / busiest) ** 0.5
                cx = 640 + column * 5.4
                cy = 92 + row * 15.5
                out.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.2f}" '
                    f'fill="{c["accent"]}"/>'
                )
        out.append(
            f'<text x="920" y="196" fill="{c["muted"]}" font-size="10.5" '
            f'text-anchor="end">one dot per day, sized by commits</text>'
        )
    else:
        out.append(
            f'<text x="779" y="144" fill="{c["muted"]}" font-size="12.5" '
            f'text-anchor="middle">Counting...</text>'
        )

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="232" '
        'viewBox="0 0 960 232" role="img" '
        'aria-label="Building in public">\n'
        "<style>text{font-family:Consolas,'DejaVu Sans Mono','Courier New',monospace;"
        "white-space:pre}</style>\n"
        f'<rect x="0.5" y="0.5" width="959" height="231" rx="14" fill="{c["bg"]}" '
        f'stroke="{c["line"]}"/>\n' + "\n".join(out) + "\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# The repo galaxy
# ---------------------------------------------------------------------------
#
# Space colours only, which is also the honest ones: a star's colour is its
# temperature, running blue-white through white and yellow to orange. No
# green stars exist, and nothing here is tinted for decoration.

STAR_TINTS = ["#cfe0ff", "#ffffff", "#fff3e0", "#ffd9ab", "#ffc08a"]
SPACE = dict(bg="#05070e", deep="#0a1020", line="#1c2638", text="#e8eefc",
             muted="#8a97b4", faint="#56627d", orbit="#1a2437")


def _seeded(text, salt=0):
    """A stable number in [0, 1) from a name.

    Seeded rather than random so the galaxy does not rearrange itself every
    six hours: a repository keeps its place until its stars change.
    """
    value = 2166136261
    for character in f"{text}:{salt}":
        value = ((value ^ ord(character)) * 16777619) & 0xFFFFFFFF
    return value / 0xFFFFFFFF


def _percent(size, total):
    """A share, never rounded down to a bare 0%."""
    share = 100 * size / total
    return "&lt;1%" if 0 < share < 0.5 else f"{share:.0f}%"


def draw_galaxy(data):
    width, height = 960, 420
    cx, cy = 640, 215
    out = []

    repos = sorted(
        data.get("galaxy", []), key=lambda r: (-r["stars"], r["name"])
    )
    total_stars = sum(r["stars"] for r in repos)
    brightest = max((r["stars"] for r in repos), default=0)

    # Background: a dark field with a faint core glow, then dust.
    out.append(
        '<defs><radialGradient id="core" cx="50%" cy="50%">'
        f'<stop offset="0%" stop-color="#1b2740" stop-opacity="0.95"/>'
        f'<stop offset="55%" stop-color="#0b1222" stop-opacity="0.5"/>'
        f'<stop offset="100%" stop-color="{SPACE["bg"]}" stop-opacity="0"/>'
        "</radialGradient></defs>"
    )
    out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="300" ry="170" fill="url(#core)"/>')

    # Background stars. A fixed seed rather than the name hash: hashing
    # consecutive integers gave visibly correlated values, and the field
    # came out as diagonal streaks instead of stars.
    field = random.Random(20261231)
    for _ in range(260):
        x = 320 + field.random() * 624
        y = 18 + field.random() * 388
        radius = 0.35 + field.random() ** 2 * 1.1
        opacity = 0.12 + field.random() ** 2 * 0.55
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.2f}" fill="#ffffff" '
            f'opacity="{opacity:.2f}"/>'
        )

    # The repositories, in orbit.
    #
    # Each one rides its own ellipse around the core, slowest on the outside,
    # the way a real system turns. The orbit comes from rank rather than a
    # free scatter so every star stays inside the picture, and the brightest
    # work sits nearest the centre.
    #
    # The motion is SMIL inside the SVG. GitHub strips JavaScript from a
    # README but renders this, so the page moves without running any code.
    count = len(repos)

    for index, repo in enumerate(repos):
        rank = index / max(count - 1, 1)
        orbit_x = 92 + 98 * rank
        orbit_y = orbit_x * 0.44
        period = 26 + 14 * index          # outer orbits take longer
        phase = _seeded(repo["name"], 5)  # so they do not set off together

        share = (repo["stars"] / brightest) if brightest else 0
        size = 2.4 + 5.6 * (share ** 0.5)
        tint = STAR_TINTS[
            int(_seeded(repo["language"] or repo["name"], 3) * len(STAR_TINTS))
        ]

        # The ellipse, as two half-arcs, and the faint ring it travels on.
        path = (
            f"M {cx - orbit_x:.1f},{cy:.1f} "
            f"a {orbit_x:.1f},{orbit_y:.1f} 0 1,0 {2 * orbit_x:.1f},0 "
            f"a {orbit_x:.1f},{orbit_y:.1f} 0 1,0 {-2 * orbit_x:.1f},0"
        )
        out.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{orbit_x:.1f}" '
            f'ry="{orbit_y:.1f}" fill="none" stroke="{SPACE["orbit"]}" '
            f'stroke-width="0.7"/>'
        )

        # The label rides with the star, centred underneath it. Beside the
        # star it ran off the canvas on the outward swing; underneath, its
        # width is split either side and the widest name still fits.
        label = shorten(repo["name"], 24)
        if repo["stars"]:
            label += f"  \u2605 {repo['stars']:,}"

        star = [
            f'<circle r="{size * 3.0:.1f}" fill="{tint}" opacity="0.10"/>',
            f'<circle r="{size:.1f}" fill="{tint}"/>',
        ]
        if index < 6:
            star.append(
                f'<text x="0" y="{size + 17:.1f}" fill="{SPACE["text"]}" '
                f'font-size="11.5" text-anchor="middle">{escape(label)}</text>'
            )

        out.append(
            f"<g>{''.join(star)}"
            f'<animateMotion dur="{period}s" repeatCount="indefinite" '
            f'begin="-{phase * period:.1f}s" path="{path}"/>'
            f"</g>"
        )

    # Heading
    out.append(
        f'<text x="34" y="52" fill="{SPACE["muted"]}" font-size="11" '
        f'letter-spacing="2">REPO GALAXY</text>'
    )
    out.append(
        f'<text x="34" y="86" fill="{SPACE["text"]}" font-size="26" '
        f'font-weight="bold">@{escape(USER)}</text>'
    )
    out.append(
        f'<text x="34" y="112" fill="{SPACE["muted"]}" font-size="13">'
        f'{total_stars:,} star{"" if total_stars == 1 else "s"} \u00b7 '
        f'{len(repos)} '
        f'{"repository" if len(repos) == 1 else "repositories"}</text>'
    )
    out.append(
        f'<text x="34" y="134" fill="{SPACE["faint"]}" font-size="11.5">'
        "Each star is a repository, sized by its stars.</text>"
    )

    languages = sorted(data.get("languages", {}).items(), key=lambda kv: -kv[1])[:4]
    total_bytes = sum(size for _, size in data.get("languages", {}).items())
    out.append(
        f'<text x="34" y="192" fill="{SPACE["muted"]}" font-size="10.5" '
        f'letter-spacing="2">ARMS</text>'
    )
    for i, (name, size) in enumerate(languages):
        y = 218 + i * 24
        tint = STAR_TINTS[int(_seeded(name, 3) * len(STAR_TINTS))]
        out.append(f'<circle cx="40" cy="{y - 4}" r="4" fill="{tint}"/>')
        out.append(
            f'<text x="54" y="{y}" fill="{SPACE["text"]}" font-size="12">'
            f"{escape(shorten(name, 14))}</text>"
        )
        if total_bytes:
            out.append(
                f'<text x="196" y="{y}" fill="{SPACE["muted"]}" font-size="12" '
                f'text-anchor="end">{_percent(size, total_bytes)}</text>'
            )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="A galaxy of {len(repos)} repositories, each star one repository">\n'
        "<style>text{font-family:Consolas,'DejaVu Sans Mono','Courier New',monospace;"
        "white-space:pre}</style>\n"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" '
        f'fill="{SPACE["bg"]}" stroke="{SPACE["line"]}"/>\n'
        + "\n".join(out)
        + "\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# The contribution signal
# ---------------------------------------------------------------------------
#
# A GitHub README cannot run JavaScript, so nothing here is playable in the
# sense of taking input. What it can do is move: this is an animated SVG,
# and a ship tracks along under the grid firing at the squares above it.
# Calling it playable would be a lie; calling it still would be a waste of
# a format that animates.

GRID_STEPS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]


def draw_signal(data):
    weeks = data.get("weeks", [])[-52:]
    cell, gap = 13, 3
    left, top = 26, 30
    width = left * 2 + len(weeks) * (cell + gap)
    height = top + 7 * (cell + gap) + 86
    out = []

    busiest = max((count for week in weeks for count in week), default=0)

    def level(count):
        """GitHub's own five-step scale, by share of the busiest day."""
        if not count:
            return 0
        share = count / busiest if busiest else 0
        return 1 + min(3, int(share * 4))

    for column, week in enumerate(weeks):
        for row, count in enumerate(week):
            x = left + column * (cell + gap)
            y = top + row * (cell + gap)
            out.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" '
                f'fill="{GRID_STEPS[level(count)]}"/>'
            )

    grid_right = left + len(weeks) * (cell + gap) - gap
    grid_bottom = top + 7 * (cell + gap) - gap
    travel = max(grid_right - left - 24, 1)
    ship_y = grid_bottom + 34

    # The ship: one slow sweep across and back, forever.
    out.append(
        f'<g transform="translate({left},{ship_y})">'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="{left},{ship_y}; {left + travel},{ship_y}; {left},{ship_y}" '
        f'dur="18s" repeatCount="indefinite"/>'
        f'<path d="M 0,-9 L 7,7 L 0,3 L -7,7 Z" fill="#58a6ff"/>'
        f'<path d="M 0,-9 L 0,3 L -7,7 Z" fill="#1f6feb"/>'
        f'<circle cx="0" cy="0" r="2" fill="#cfe0ff"/>'
        f"</g>"
    )

    # A shot leaving the ship and climbing through the grid. It travels with
    # the ship, so the two stay joined.
    out.append(
        f'<g transform="translate({left},{ship_y})">'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="{left},{ship_y}; {left + travel},{ship_y}; {left},{ship_y}" '
        f'dur="18s" repeatCount="indefinite"/>'
        f'<rect x="-1.5" y="-18" width="3" height="9" rx="1.5" fill="#79c0ff">'
        f'<animate attributeName="y" values="-18;-{grid_bottom - top + 30}" '
        f'dur="1.4s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="1;1;0" dur="1.4s" '
        f'repeatCount="indefinite"/>'
        f"</rect></g>"
    )

    # Three squares flicker, as though they were just hit.
    for i in range(3):
        if not weeks:
            break
        column = int(_seeded("hit", i) * len(weeks))
        row = int(_seeded("hitr", i) * 7)
        x = left + column * (cell + gap)
        y = top + row * (cell + gap)
        out.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" '
            f'fill="#39d353" opacity="0">'
            f'<animate attributeName="opacity" values="0;0.9;0" dur="{2.6 + i * 0.7:.1f}s" '
            f'begin="{i * 0.9:.1f}s" repeatCount="indefinite"/></rect>'
        )

    out.append(
        f'<text x="{left}" y="20" fill="{SPACE["muted"]}" font-size="11" '
        f'letter-spacing="2">SIGNAL \u00b7 LAST 52 WEEKS</text>'
    )
    out.append(
        f'<text x="{left}" y="{height - 16}" fill="{SPACE["faint"]}" font-size="11">'
        f'{data.get("contributions", 0):,} contributions. '
        "Animated, not playable \u2014 a README cannot run code.</text>"
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="A year of contributions, with a ship moving beneath them">\n'
        "<style>text{font-family:Consolas,'DejaVu Sans Mono','Courier New',monospace}</style>\n"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" '
        f'fill="{SPACE["bg"]}" stroke="{SPACE["line"]}"/>\n'
        + "\n".join(out)
        + "\n</svg>\n"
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


def save(filename, markup):
    with open(filename, "w", encoding="utf-8", newline="\n") as f:
        f.write(markup)


def write(data):
    for filename, colours in THEMES.items():
        save(filename, draw(data, colours))
        save(filename.replace("mode", "quote"), draw_quote(data, colours))
        save(filename.replace("mode", "stats"), draw_stats(data, colours))

    # One version of each of these: space is dark in both themes, and the
    # contribution grid is GitHub's own green on dark either way.
    save("galaxy.svg", draw_galaxy(data))
    save("signal.svg", draw_signal(data))

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    start, end = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
    before, rest = readme.split(start)
    after = rest.split(end)[1]
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{before}{start}\n{project_list(data['projects'])}\n{end}{after}")


if __name__ == "__main__":
    write(collect())
