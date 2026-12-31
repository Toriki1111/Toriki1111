"""Render a self-contained profile SVG from GitHub's contribution calendar."""
import argparse
from pixel import pixel_labels
import base64
import datetime as dt
import json
import math
import os
import random
from pathlib import Path
import tempfile
import urllib.request
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OWNER = "Toriki1111"
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def planet_level(count):
    if type(count) is not int or count < 0:
        raise ValueError("Invalid contribution count")
    return sum(count >= n for n in (1, 4, 8, 13, 21))

def calendar_days(calendar):
    """Reject invalid/partial response rather than displaying false zeroes."""
    days = []
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            count = day["contributionCount"]
            planet_level(count)
            if days and date != days[-1][0] + dt.timedelta(days=1):
                raise ValueError("Missing, duplicated or unordered contribution day")
            days.append((date, count))
    if not days or len(days) > 378 or sum(n for _, n in days) != calendar["totalContributions"]:
        raise ValueError(f"Incomplete or inconsistent calendar: days={len(days)}, daily total={sum(n for _, n in days)}, reported total={calendar['totalContributions']}")
    return days

def query_calendar(token, login=OWNER):
    if not token:
        raise ValueError("GitHub token required; use the workflow or --pending.")
    body = json.dumps({"query":QUERY, "variables":{"login":login}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization":f"Bearer {token}", "Content-Type":"application/json",
        "User-Agent":"Toriki-Orbital-Profile/1.0"
    }, method="POST")
    with urllib.request.urlopen(req, timeout=25) as response:
        data = json.load(response)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise ValueError("GitHub did not supply a contribution calendar. Existing SVG was not replaced.")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def t(x,y,label,size=12,color="#aebbc5",weight=400,align="start",space=0):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, Helvetica, sans-serif" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{align}" letter-spacing="{space}">{escape(label)}</text>')

def planet(x,y,count,scale=1):
    level = planet_level(count)
    return f'<use href="#planet{level}" transform="translate({x} {y}) scale({scale})"/>'


def planet_sprites():
    colors = [("#222d36", "#35424d", "#52606a"), ("#2c4056", "#627d96", "#99afbf"),
              ("#275782", "#5796c6", "#afd9f8"), ("#104da1", "#228bfa", "#91e6ff"),
              ("#1658ed", "#61caff", "#cefaff"), ("#4788fd", "#b0ecff", "#ffffff")]
    parts = ["<defs>"]
    for level, (shade, base, light) in enumerate(colors):
        parts.append(f'<g id="planet{level}">')
        if level >= 4:
            parts.append('<path fill="#248fff" opacity=".3" d="M-5-8H5v3h3V5H5v3H-5V5h-3V-5h3Z"/>')
        parts.extend((
            f'<path fill="{shade}" d="M-3-5H3v2h2V3H3v2H-3V3h-2V-3h2Z"/>',
            f'<path fill="{base}" d="M-3-5H3v6H1v2h-4V1h-2V-3h2Z"/>',
            f'<path fill="{light}" d="M-3-3H1v2h-2v2h-2Z"/>',
        ))
        if level >= 3:
            parts.append(f'<path fill="{light}" d="M-8 3h4V1h6v-2h4v-2h2v4H4v2h-6v2h-6Z"/>')
        parts.append('</g>')
    return ''.join(parts) + '</defs>'


def image_layer():
    extensions={"png":"image/png","jpg":"image/jpeg","jpeg":"image/jpeg","webp":"image/webp"}
    for ext,mime in extensions.items():
        path=ROOT/"images"/f"background.{ext}"
        if path.is_file():
            if path.stat().st_size > 5*1024*1024:
                raise ValueError("Background must be 5 MiB or smaller.")
            data=base64.b64encode(path.read_bytes()).decode()
            return (f'<image x="20" y="76" width="1160" height="397" clip-path="url(#heroClip)" '
                    f'preserveAspectRatio="xMidYMid slice" href="data:{mime};base64,{data}"/>'
                    '<rect x="20" y="76" width="1160" height="397" fill="#03080f" opacity=".22"/>')
    return ""

FLIGHT_SPEED = 0.70

def flight_plan(cells, seed=None):
    empty = [cell for cell in cells if cell[4] == 0]
    random.Random(seed).shuffle(empty)
    remaining = [cell for cell in cells if cell[4] > 0]
    x, y, direction, tick = 24, 568, 1, 12
    while empty or remaining:
        if empty:
            target = empty.pop()
        else:
            # Break ties between active days by distance.
            target = min(remaining, key=lambda c: (c[4], (c[2]-x)**2 + (c[3]-y)**2))
            remaining.remove(target)
        row, col, nx, ny, count = target
        if nx != x:
            direction = 1 if nx > x else -1
        # Keep the rocket inside the calendar at both edges.
        if nx < 200:
            direction = -1
        elif nx > 1000:
            direction = 1
        distance = ((nx-x)**2 + (ny-y)**2)**0.5
        tick += (2 + round(distance / 95)) / FLIGHT_SPEED
        yield tick, row, col, nx, ny, direction
        x, y = nx, ny
        tick += 5


def laser_run(cells, seed):
    route = list(flight_plan(cells, seed))
    if not route:
        return ""
    last, _, _, x, y, direction = route[-1]
    exit_x = 1220 if direction > 0 else -20
    beats = last + 5 + max(1, round(abs(exit_x-x) / 95)) / FLIGHT_SPEED
    duration = round(beats * 120)

    def pct(beat):
        return f"{100 * beat / beats:.4f}%"

    motion, turns, rules = [], [], []
    aim, beams, bursts = [], [], []
    departure = 0
    for index, (beat, row, col, x, y, direction) in enumerate(route):
        # Fire toward the outer rows from inside the grid. Alternate on the middle row.
        sign = -1 if row < 3 or (row == 3 and index % 2) else 1
        angle = sign * min((45, 25, 35)[index % 3], 30 if row == 3 else 45)
        radians = math.radians(angle)
        origin = x - direction * 96 * math.cos(radians)
        height = y - 96 * math.sin(radians)
        turns.append(f"{pct(departure)}{{transform:scaleX({direction})}}")
        departure = beat + 5
        # Hold position until the beam fades.
        motion.append(f"{pct(beat)},{pct(departure)}{{transform:translate({origin:.3f}px,{height:.3f}px)}}")
        fire = round(beat * 120)
        impact = fire + 144
        rules.append(f"#day{col}_{row}{{animation:destroy 60ms {impact}ms forwards}}")
        # Reuse one laser and one burst attached to the ship for the whole flight.
        aim.append(f"{pct(beat)}{{transform:rotate({angle}deg)}}")
        beams.extend((
            f"{pct(beat)}{{transform:scaleX(0);opacity:0}}",
            f"{pct(beat+.01)}{{opacity:1}}",
            f"{pct(beat+1.2)},{pct(beat+3.69)}{{transform:scaleX(1);opacity:1}}",
            f"{pct(beat+4.5)}{{transform:scaleX(1);opacity:0}}",
        ))
        bursts.extend((
            f"{pct(beat+1.2)}{{transform:scale(.3);opacity:0}}",
            f"{pct(beat+1.21)}{{opacity:1}}",
            f"{pct(beat+2.63)}{{opacity:1}}",
            f"{pct(beat+574/120)}{{transform:scale(1.65);opacity:0}}",
        ))
    return "\n".join([
        '<defs><g id="ray">',
        '<path d="M0 0H96" stroke="#ff382c" stroke-width="10" opacity=".58"/>',
        '<path d="M0 0H96" stroke="#ff733b" stroke-width="6" stroke-dasharray="7 1"/>',
        '<path d="M0 0H96" stroke="#fff9c5" stroke-width="2"/>',
        '</g><g id="debris" shape-rendering="crispEdges">',
        '<path fill="#ff803f" d="M-12-2h4v4h-4zM8-2h4v4h-4zM-2-12h4v4h-4zM-2 8h4v4h-4z"/>',
        '<path fill="#ffe78b" d="M-9-9h3v3h-3zM6-9h3v3h-3zM-9 6h3v3h-3zM6 6h3v3h-3z"/>',
        '<path fill="#fff" d="M-2-5h4v3h3v4h-3v3h-4v-3h-3v-4h3z"/></g></defs>',
        "<style>",
        "#runner,.beam,.burst{display:none}",
        "@media (prefers-reduced-motion:no-preference){",
        f"#runner{{animation:{duration}ms linear forwards}}",
        *rules,
        "@keyframes destroy{to{opacity:0}}",
        ".beam,.burst{display:inline;opacity:0}",
        f"#aim{{animation:aim {duration}ms steps(1,end) forwards}}",
        "@keyframes aim{", *aim, "}",
        f".beam{{animation:fire {duration}ms linear}}",
        "@keyframes fire{", *beams, "}",
        f".burst{{animation:explode {duration}ms ease-out}}",
        "@keyframes explode{", *bursts, "}",
        # Four pixel frames per 133.33 ms stroke, independent of flight speed.
        f".plume{{animation:burn {4000/30:.6f}ms steps(4) alternate {duration*30/4000};transform-origin:-16px 5px}}",
        "@keyframes burn{to{transform:scaleX(.55)}}",
        f"#ship{{animation:face {duration}ms steps(1,end) forwards}}",
        "@keyframes face{", *turns, "}",
        "#runner{display:inline;animation-name:run}",
        "@keyframes run{",
        f"0%,{pct(12)}{{transform:translate(24px,568px);opacity:0}}",
        f"{pct(route[0][0])},{pct(last+5)}{{opacity:1}}",
        *motion,
        f"100%{{transform:translate({exit_x}px,{y}px);opacity:0}}",
        "}}",
        "</style>",
        '<g id="runner" display="none"><g id="ship">'
        '<g id="aim"><use class="beam" href="#ray"/>'
        '<g transform="translate(96 0)"><use class="burst" href="#debris"/></g></g>'
        '<use href="#rocket"/><path fill="#ffe189" d="M-6-2h7v4h-7z"/></g></g>',
    ])


def render(days):
    frame=(ASSETS/"banners"/"frame.svg").read_text(encoding="utf-8").removesuffix("</svg>")
    layer=image_layer()
    frame=frame.replace("<!-- BACKGROUND -->",layer)
    s=[frame,planet_sprites(),'<rect x="20" y="473" width="1160" height="263" fill="#080e16"/>',
       '<line x1="20" y1="473" x2="1180" y2="473" stroke="#e7ac48" stroke-width="2"/>',
       t(44,507,"02  /  ACTIVITY",20,"#e8e6db",700,space=1),
       '<rect x="896" y="486" width="260" height="27" fill="none" stroke="#475460"/>']
    if days is None:
        s += [t(1026,504,"AWAITING GITHUB DATA",11,"#e8b96b",700,"middle"),
              t(600,614,"The calendar will appear after the first successful refresh.",15,"#aebbc5",400,"middle")]
    else:
        s.append(t(1026,504,f"{sum(n for _,n in days):,} CONTRIBUTIONS",11,"#e8b96b",700,"middle"))
        start=days[0][0]-dt.timedelta(days=(days[0][0].weekday()+1)%7)
        x0,y0,stride=80,568,20.0
        cells = []
        # Leading boundary weeks can include the same month a year earlier.
        end = days[-1][0]
        first_label = end.year * 12 + end.month - 11
        months = list(dict.fromkeys(
            day.strftime("%b").upper() for day, _ in days
            if day.year * 12 + day.month >= first_label
        ))
        # The heading uses equal slots while the calendar retains its weekly grid.
        width = ((end - start).days // 7 + 1) * stride
        for index, label in enumerate(months):
            center = x0 - stride / 2 + (index + 0.5) * width / len(months)
            s.append(t(round(center, 3), 550, label, 11, align="middle"))
        for day,count in days:
            offset=(day-start).days
            col,row=divmod(offset,7)
            x,y=x0+col*stride,y0+row*19
            cells.append((row, col, x, y, count))
            s.append(f'<g class="planet" id="day{col}_{row}"><title>{day.isoformat()}: {count} contributions</title>{planet(x,y,count)}</g>')
        # Shuffle once per calendar day so retries produce the same SVG.
        s.append(laser_run(cells, days[-1][0].toordinal()))
    s += ['<line x1="44" y1="699" x2="1156" y2="699" stroke="#3d4956"/>',
          t(44,720,"THERMAL INDEX",11,"#e6ac48",700,space=1)]
    for ix,(n,label) in enumerate(zip([0,1,4,8,13,21],["0","1–3","4–7","8–12","13–20","21+"])):
        x=228+ix*140
        s.extend((planet(x,716,n,1.1),t(x+13,720,label,10)))
    s.extend((t(1156,720,"COOL → BLUE-HOT",11,"#8bbcf7",700,"end",1),"</svg>"))
    return pixel_labels("\n".join(s)+"\n")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--pending",action="store_true",help="Render without using or inventing calendar data.")
    args=parser.parse_args()
    days=None if args.pending else calendar_days(query_calendar(os.environ.get("GITHUB_TOKEN")))
    svg=render(days)
    target=ASSETS/"widgets"/"orbital-rings.svg"
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=target.parent,delete=False) as output:
        output.write(svg)
        path=Path(output.name)
    path.replace(target)
    print("Rendered pending profile." if days is None else f"Rendered {len(days)} days from GitHub.")

if __name__=="__main__": main()
