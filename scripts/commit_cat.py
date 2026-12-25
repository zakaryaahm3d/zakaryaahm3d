"""Draws assets/commit-cat.svg from your contribution graph. Standard library only.
Run with --sample for made-up data."""
import base64, datetime, json, math, os, random, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = json.loads((HERE / "art.json").read_text())
SHEET = base64.b64encode((HERE / "oneko.png").read_bytes()).decode()
INK, PAPER = "#1A1A1A", "#fdf9f0"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
FILL = ["#ece6d8", "#ffe7bd", "#ffc567", "#e09a1f", "#9a6400"]
STEP, CELL, X0, Y0 = 18, 16, 24, 74
# sprite sheet cells (column, row)
FRAMES = {"E": [(3, 0), (3, 1)], "W": [(4, 2), (4, 3)], "N": [(1, 2), (1, 3)], "S": [(6, 3), (7, 2)],
          "NE": [(0, 2), (0, 3)], "NW": [(1, 0), (1, 1)], "SE": [(5, 1), (5, 2)], "SW": [(5, 3), (6, 1)],
          "eat": [(5, 0), (6, 0), (7, 0)], "sleep": [(2, 0), (2, 1)], "tired": [(3, 2)]}


def fetch(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{weekday contributionLevel contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
                                 json.dumps({"query": query, "variables": {"u": user}}).encode(),
                                 {"Authorization": f"bearer {token}", "User-Agent": "commit-cat"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub said: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["weekday"], LEVELS[d["contributionLevel"]], d["contributionCount"])
              for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def sample():
    rng, weeks = random.Random(7), []
    for w in range(53):
        busy = 0 if 18 <= w <= 22 or 39 <= w <= 41 else rng.choice([.1, .25, .5])
        days = []
        for d in range(7):
            lvl = rng.choice([1, 1, 2, 3, 4]) if rng.random() < busy else 0
            days.append((d, lvl, lvl * 2))
        weeks.append(days)
    return weeks, sum(c for w in weeks for _, _, c in w)


def centre(w, d):
    return X0 + w * STEP + CELL / 2, Y0 + d * STEP + CELL / 2


def plan(weeks):
    """Returns timeline segments (start, end, pose, from, to), eat times and nap count."""
    targets, naps_after, empty, up = [], set(), 0, False
    for w, days in enumerate(weeks):
        active = [d for d, lvl, _ in days if lvl]
        if not active:
            empty += 1
            continue
        if empty >= 3 and targets:
            naps_after.add(len(targets) - 1)
        empty = 0
        targets += [(w, d) for d in sorted(active, reverse=up)]
        up = not up
    pts = [centre(w, d) for w, d in targets]
    start = (X0 - 4, Y0 + 3 * STEP)
    dist = sum(math.dist(a, b) for a, b in zip([start] + pts, pts))
    speed = max(70, dist / 40)
    segs, eaten, t, pos = [], {}, 0.0, start

    def add(dur, pose, a, b):
        nonlocal t
        segs.append((t, t + dur, pose, a, b))
        t += dur

    for i, (cell, p) in enumerate(zip(targets, pts)):
        dx, dy = p[0] - pos[0], p[1] - pos[1]
        length = math.hypot(dx, dy)
        if length:
            angle = round(math.degrees(math.atan2(dy, dx)) / 45) % 8
            add(length / speed, ["E", "SE", "S", "SW", "W", "NW", "N", "NE"][angle], pos, p)
        eaten[cell] = t
        pos = p
        if i in naps_after:
            add(.5, "tired", p, p)
            add(2.0, "sleep", p, p)
    add(1.2, "eat", pos, pos)
    add(.8, "tired", pos, pos)
    add(5.0, "sleep", pos, pos)
    return segs, eaten, len(naps_after) + 1


def animate(attr, values, times, total, mode="discrete"):
    return (f'<animate attributeName="{attr}" calcMode="{mode}" dur="{total:.2f}s" repeatCount="indefinite" '
            f'values="{";".join(values)}" keyTimes="{";".join(f"{x / total:.5f}" for x in times)}"/>')


def render(weeks, total_count, is_sample):
    segs, eaten, naps = plan(weeks)
    total = segs[-1][1]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 250" width="1000" height="250">',
           f'<rect x="3" y="3" width="994" height="244" fill="{PAPER}" stroke="{INK}" stroke-width="6"/>',
           f'<g transform="translate(924,6)">{ART["web"].replace("currentColor", INK)}</g>', ART["title"]]
    note = "SAMPLE DATA until the first run" if is_sample else "the last 12 months, updated daily"
    mono = 'font-family="Courier New,Courier,monospace" font-weight="bold"'
    out.append(f'<text x="380" y="44" font-size="15" {mono} fill="{INK}">{note}</text>')
    for w, days in enumerate(weeks[-53:]):
        for d, lvl, _ in days:
            x, y = X0 + w * STEP, Y0 + d * STEP
            out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{FILL[0]}"/>')
            if not lvl:
                continue
            when = eaten[(w, d)]
            icon = lambda body, colour: f'<g transform="translate({x + 1},{y + 1}) scale({14 / 512})" fill="{colour}">{body.replace("currentColor", colour)}</g>'
            fresh = f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{FILL[lvl]}"/>{icon(ART["fish"], INK if lvl < 4 else PAPER)}'
            out.append(f'<g>{icon(ART["paw"], "#9a917f")}</g><g>{fresh}{animate("opacity", ["1", "0"], [0, when], total)}</g>')
    # cat position
    times, pos = [0.0], [segs[0][3]]
    for _, end, _, _, b in segs:
        times.append(end)
        pos.append(b)
    out.append(f'<g><animateTransform attributeName="transform" type="translate" dur="{total:.2f}s" repeatCount="indefinite" '
               f'values="{";".join(f"{x:.1f},{y:.1f}" for x, y in pos)}" keyTimes="{";".join(f"{t / total:.5f}" for t in times)}"/>')
    # which sprite frame shows when
    shown, i, t, tick = [], 0, 0.0, 0.14
    while t < total:
        while t >= segs[i][1]:
            i += 1
        pose = segs[i][2]
        frames = FRAMES[pose]
        step = int(t / (.6 if pose == "sleep" else tick))
        shown.append((t, frames[step % len(frames)]))
        t += tick
    out.append(f'<image id="sheet" width="0" height="0" href="data:image/png;base64,{SHEET}"/>'.replace("<image", "<defs><image", 1)
               .replace('width="0" height="0"', 'width="256" height="128" style="image-rendering:pixelated"') + "</defs>")
    for frame in sorted({f for _, f in shown}):
        values, keys, last = [], [], None
        for when, f in shown:
            v = "1" if f == frame else "0"
            if v != last:
                values.append(v)
                keys.append(when)
                last = v
        c, r = frame
        out.append(f'<g opacity="0">{animate("opacity", values, keys, total)}<svg x="-22" y="-26" width="44" height="44" '
                   f'viewBox="{c * 32} {r * 32} 32 32"><use href="#sheet"/></svg></g>')
    out.append("</g>")
    days = sum(1 for w in weeks for _, lvl, _ in w if lvl)
    out.append(f'<text x="24" y="228" font-size="15" {mono} fill="{INK}">contributions: {total_count}   '
               f'active days: {days}</text>')
    out.append(f'<text x="976" y="228" font-size="13" {mono} fill="{INK}" text-anchor="end">updated {datetime.date.today()}</text></svg>')
    return "".join(out)


if __name__ == "__main__":
    is_sample = "--sample" in sys.argv
    weeks, count = sample() if is_sample else fetch(os.environ["GITHUB_USER"], os.environ["GITHUB_TOKEN"])
    target = HERE.parent / "assets" / "commit-cat.svg"
    target.parent.mkdir(exist_ok=True)
    target.write_text(render(weeks[-53:], count, is_sample))
    print("wrote", target)
