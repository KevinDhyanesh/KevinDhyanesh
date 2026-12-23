"""Draws dist/contributions.svg: the last 13 weeks of commits as a night sky.

It counts commits on the default branch of every public, non-fork repo, instead
of reading GitHub's contribution calendar, which can report zero for a profile.
Standard library only. Usage: GH_USER=name GITHUB_TOKEN=... python night_sky.py
"""
import collections, datetime as dt, json, math, os, pathlib, urllib.error, urllib.request

WEEKS, LOOP = 13, 16
ZONE = dt.timezone(dt.timedelta(hours=5, minutes=30))  # count each day in Indian time
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Arial, sans-serif"
COLOURS = ["#B9A6FF", "#D5A7E6", "#F2A7C3", "#F7B07C"]  # quiet day to busy day


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "night-sky"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + path, headers=headers), timeout=30) as r:
        return json.load(r)


def pages(path):
    page = 1
    while True:
        batch = get(f"{path}&per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def count_commits(user, start):
    days = collections.Counter()
    since = dt.datetime.combine(start, dt.time(), ZONE).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for repo in pages(f"/users/{user}/repos?type=owner"):
        if repo["fork"] or repo["private"]:
            continue
        try:
            for c in pages(f"/repos/{repo['full_name']}/commits?since={since}"):
                if ((c["author"] or {}).get("login") or "").lower() == user.lower():
                    when = dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))
                    days[when.astimezone(ZONE).date()] += 1
        except urllib.error.HTTPError as e:
            if e.code != 409:  # 409 is an empty repo
                raise
    return days


def draw(days, today):
    start = first_day(today)
    X, Y, DX, DY = 134, 92, 80, 27
    spot = lambda d: (X + (d - start).days // 7 * DX, Y + (d - start).days % 7 * DY)
    text = lambda x, y, s, size=14, fill="#9196BC", anchor="start": (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{SANS}" font-size="{size}" fill="{fill}">{s}</text>')
    span = [start + dt.timedelta(i) for i in range((today - start).days + 1)]
    lit = [d for d in span if days[d]]
    total, top = sum(days[d] for d in lit), max((days[d] for d in lit), default=1)
    nice = lambda d: f"{d.day} {d:%B}"
    plural = lambda n: f"{n} commit{'' if n == 1 else 's'}"
    head = f"{plural(total)} in the last three months"
    tail = ""
    if lit:
        best = max(lit, key=lambda d: days[d])
        tail = f"Brightest day: {nice(best)}, {plural(days[best])}"

    out = [text(64, 50, head, 18, "#EDEBFA"), text(1136, 50, tail, 15.5, anchor="end")]
    out += [text(X - 22, Y + r * DY + 5, n, 13, anchor="end") for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    for w in range(WEEKS):
        first = next((d for d in span[w * 7:w * 7 + 7] if d.day == 1), None)
        if first:
            out.append(text(X + w * DX, Y + 7 * DY + 14, f"{first:%b}", 13, anchor="middle"))
    out.append('<g fill="#9196BC" fill-opacity=".34">' + "".join(
        '<circle cx="%d" cy="%d" r="2"/>' % spot(d) for d in span if not days[d]) + "</g>")

    # Each lit day gets a landing time, oldest first.
    at = {d: 0.9 + 6.2 * i / max(1, len(lit) - 1) for i, d in enumerate(lit)}

    peaks = {}
    for d in lit:
        w = (d - start).days // 7
        if w not in peaks or days[d] > days[peaks[w]]:
            peaks[w] = d
    peaks = list(peaks.values())
    for a, b in zip(peaks, peaks[1:]):
        (x1, y1), (x2, y2) = spot(a), spot(b)
        out.append(f'<path class="join" pathLength="1" d="M{x1} {y1}L{x2} {y2}" style="animation-delay:{max(at[a], at[b]) + .5:.2f}s"/>')

    # Shooting stars go to the 14 busiest days; the rest light up on their own.
    for d in sorted(sorted(lit, key=lambda d: -days[d])[:14]):
        x, y = spot(d)
        out.append(f'<g transform="translate({x} {y}) rotate(-32)"><path class="fall" d="M0 0H92" stroke="url(#tail)" style="animation-delay:{at[d] - .5:.2f}s"/></g>')

    for i, d in enumerate(lit):
        x, y = spot(d)
        k = math.sqrt(days[d] / top)
        c, r = COLOURS[min(3, int(k * 4))], 3 + 4 * k
        delay = f'style="animation-delay:{at[d]:.2f}s"'
        s, q = 8 + 13 * k, 1.2 + 1.2 * k
        ray = f"M0 {-s:.1f}L{q:.1f} {-q:.1f}L{s:.1f} 0L{q:.1f} {q:.1f}L0 {s:.1f}L{-q:.1f} {q:.1f}L{-s:.1f} 0L{-q:.1f} {-q:.1f}Z"
        out.append(
            f'<g transform="translate({x} {y})"><circle r="2" fill="#9196BC" fill-opacity=".34"/>'
            f'<circle class="ring" r="{s + 6:.1f}" stroke="{c}" {delay}/>'
            f'<g class="star" {delay} fill="{c}"><circle r="{s + 3:.1f}" fill="url(#g{COLOURS.index(c)})"/>'
            f'<g class="tw" style="animation-delay:{-(i * 1.37) % 4:.2f}s"><path d="{ray}"/></g>'
            f'<circle r="{r * .55:.1f}" fill="#FFF" fill-opacity=".9"/></g></g>')

    glows = "".join(f'<radialGradient id="g{i}"><stop offset="0" stop-color="{c}" stop-opacity=".5"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(COLOURS))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="320" viewBox="0 0 1200 320" role="img" aria-labelledby="t d">
<title id="t">Commits as a night sky</title><desc id="d">{head}. {tail}. Every dot is a day; shooting stars light up the days with commits.</desc>
<defs><radialGradient id="bg" cx=".72" cy=".35" r=".9"><stop offset="0" stop-color="#1D2242"/><stop offset="1" stop-color="#161A33"/></radialGradient>
<linearGradient id="tail" gradientUnits="userSpaceOnUse" x1="0" x2="92"><stop offset="0" stop-color="#FFF"/><stop offset=".25" stop-color="#F7B07C" stop-opacity=".8"/><stop offset="1" stop-color="#B9A6FF" stop-opacity="0"/></linearGradient>{glows}
<clipPath id="f"><rect width="1200" height="320" rx="22"/></clipPath></defs>
<style>
 .star {{ animation: star {LOOP}s ease-out infinite backwards; }}
 .ring {{ fill: none; stroke-width: 1.5; opacity: 0; animation: ring {LOOP}s ease-out infinite backwards; }}
 .fall {{ fill: none; stroke-width: 2.4; stroke-linecap: round; opacity: 0; animation: fall {LOOP}s linear infinite backwards; }}
 .join {{ stroke: #EDEBFA; stroke-opacity: .3; stroke-width: 1.3; stroke-dasharray: 1 1; animation: join {LOOP}s ease-in-out infinite backwards; }}
 .tw {{ animation: tw 4s ease-in-out infinite; }}
 @keyframes star {{ 0% {{ opacity: 0; transform: scale(0); }} 2% {{ opacity: 1; transform: scale(1.45); }} 5%, 93% {{ opacity: 1; transform: scale(1); }} 98%, 100% {{ opacity: 0; transform: scale(.3); }} }}
 @keyframes ring {{ 0% {{ opacity: 0; transform: scale(.2); }} .3% {{ opacity: .9; }} 7%, 100% {{ opacity: 0; transform: scale(1.7); }} }}
 @keyframes fall {{ 0% {{ opacity: 0; transform: translateX(330px); }} 1% {{ opacity: 1; }} 3.1% {{ opacity: 1; transform: translateX(0); }} 4%, 100% {{ opacity: 0; transform: translateX(0); }} }}
 @keyframes join {{ 0% {{ stroke-dashoffset: 1; opacity: 1; }} 5%, 88% {{ stroke-dashoffset: 0; opacity: 1; }} 92%, 100% {{ stroke-dashoffset: 0; opacity: 0; }} }}
 @keyframes tw {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .55; }} }}
 @media (prefers-reduced-motion: reduce) {{ .star, .ring, .fall, .join, .tw {{ animation: none; }} }}
</style>
<g clip-path="url(#f)"><rect width="1200" height="320" fill="url(#bg)"/>
{chr(10).join(out)}
</g></svg>
'''


def first_day(today):
    """The Sunday that starts the 13-week window ending this week."""
    return today - dt.timedelta(days=(today.weekday() + 1) % 7 + 7 * (WEEKS - 1))


if __name__ == "__main__":
    today = dt.datetime.now(ZONE).date()
    days = count_commits(os.environ["GH_USER"], first_day(today))
    print(f"{sum(days.values())} commits on {len(days)} days")
    pathlib.Path("dist").mkdir(exist_ok=True)
    pathlib.Path("dist/contributions.svg").write_text(draw(days, today), encoding="utf-8")
