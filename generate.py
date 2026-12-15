#!/usr/bin/env python3
"""Forge the GitHub profile SVGs (banner, 6 quest rows, battle record) in dark + light. Standard library only.
Run daily by .github/workflows/forge.yml. Set GITHUB_TOKEN for the contribution calendar (GraphQL needs auth)."""
import datetime as dt, html, json, os, random, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
USER = 'Aniket43210'
NAME = ('ANIKET', 'SINGH')
TODAY = dt.datetime.now(dt.timezone.utc).date()

PALETTES = {
    # monochrome steel; red is a sparing accent (blade, embers, status dots)
    'dark': dict(bg='#0c0c0d', ink='#ecebe8', soft='#a9a7a4', muted='#76747a', line='#2f2e31', faint='#1b1b1d', shine='#ffffff',
                 accent='#d8344a', levels=['#1b1b1d', '#3a393d', '#66646a', '#a3a1a6', '#ecebe8']),
    'light': dict(bg='#f8f7f4', ink='#1c1b1d', soft='#545357', muted='#6e6c72', line='#cfcdc9', faint='#e8e6e1', shine='#000000',
                  accent='#b4243a', levels=['#e8e6e1', '#c4c1bd', '#8f8c91', '#55535a', '#1c1b1d']),
}

# (key, title, subtitle, tags, link, repo or None, metric for repo-less work)
QUESTS = [
    ('fcforum', 'FC MOBILE FORUM', 'Edge backend for the largest FC Mobile community',
     ['Cloudflare Workers', 'D1', 'KV', 'R2', 'TypeScript'], 'https://www.fcmobileforum.com', None, ('550K+', 'MONTHLY ACTIVE USERS')),
    ('career', 'CAREER PREDICTION API', 'Hierarchical XGBoost + SHAP career recommender',
     ['Python', 'FastAPI', 'XGBoost', 'SHAP', 'Kubernetes'], f'https://github.com/{USER}/project-3', 'project-3', None),
    ('stellar', 'STELLAR ANALYSIS PLATFORM', 'Multi-modal ML on SDSS, Gaia and TESS star data',
     ['Python', 'CNN', 'Transformers', 'REST API'], f'https://github.com/{USER}/project-2', 'project-2', None),
    ('finance', 'FINANCE TRACKER', 'Bank-synced personal finance dashboard',
     ['React', 'Express', 'PostgreSQL', 'JWT'], f'https://github.com/{USER}/personal', 'personal', None),
    ('rapidlink', 'RAPID LINK AI', 'AI symptom triage chat + nearby hospital finder',
     ['Node.js', 'Socket.io', 'React', 'LLM'], f'https://github.com/{USER}/RAPID-LINK-AI', 'RAPID-LINK-AI', None),
    ('portfolio', 'COMIC PORTFOLIO', 'Comic-book portfolio: halftone shader, glitch type, on twos',
     ['React', 'TanStack Start', 'Tailwind', 'WebGL'], 'https://archive-to-app-brown.vercel.app', 'archive-to-app', None),
]
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI']

FONT = {  # 5x7 pixel glyphs, only the letters NAME uses
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'N': ['#...#', '##..#', '##..#', '#.#.#', '#..##', '#..##', '#...#'],
    'I': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '#####'],
    'K': ['#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'S': ['.####', '#....', '#....', '.###.', '....#', '....#', '####.'],
    'G': ['.###.', '#...#', '#....', '#.###', '#...#', '#...#', '.###.'],
    'H': ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
}

MONO = 'ui-monospace, SFMono-Regular, Consolas, Liberation Mono, monospace'
SANS = 'Segoe UI, Helvetica Neue, Arial, sans-serif'
STYLE = '''<style>
.px{animation:pop .45s ease-out both}.fade{animation:fade .8s ease-out both}
.pulse{animation:pulse 2.4s ease-in-out infinite}
@keyframes pop{0%{opacity:0;transform:scale(.2)}100%{opacity:1;transform:scale(1)}}
@keyframes fade{0%{opacity:0;transform:translateY(6px)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>'''


# ---------- data ----------

def fetch(path, body=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'oath-profile', 'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request('https://api.github.com' + path, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, (json.load(r) if r.status != 204 else None)


def participation(repo):
    """52 weekly commit counts by the owner; GitHub answers 202 while it computes, so retry briefly."""
    for _ in range(4):
        status, data = fetch(f'/repos/{USER}/{repo}/stats/participation')
        if status == 200 and data and data.get('owner'):
            return data['owner']
        time.sleep(3)
    return [0] * 52


def calendar():
    if not os.environ.get('GITHUB_TOKEN'):
        print('warning: no GITHUB_TOKEN, contribution calendar skipped')
        return None
    q = 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'
    _, data = fetch('/graphql', {'query': q, 'variables': {'l': USER}})
    if 'errors' in data:
        print('warning: GraphQL failed, calendar skipped:', data['errors'][0].get('message'))
        return None
    return data['data']['user']['contributionsCollection']['contributionCalendar']


def streaks(days):
    """days: [(date_iso, count)] oldest first. Current streak may skip today (the day is not over)."""
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current, rest = 0, list(days)
    if rest and rest[-1][1] == 0:
        rest.pop()
    for _, n in reversed(rest):
        if not n:
            break
        current += 1
    return current, longest


def get_data():
    _, u = fetch(f'/users/{USER}')
    repos = []
    for page in range(1, 20):
        _, batch = fetch(f'/users/{USER}/repos?type=owner&per_page=100&page={page}')
        repos += batch
        if len(batch) < 100:
            break
    own = [r for r in repos if not r['fork'] and not r['private']]
    langs = {}
    for r in own:
        _, ls = fetch(f"/repos/{USER}/{r['name']}/languages")
        for k, v in ls.items():
            langs[k] = langs.get(k, 0) + v
    by_name = {r['name']: r for r in repos}
    quests = {}
    for key, *_, repo, _metric in QUESTS:
        if repo and repo in by_name:
            r = by_name[repo]
            quests[key] = dict(lang=r['language'] or '-', stars=r['stargazers_count'],
                               pushed=r['pushed_at'][:10], weeks=participation(repo))
    cal = calendar()
    days = [(d['date'], d['contributionCount'], d['contributionLevel']) for w in cal['weeks'] for d in w['contributionDays']] if cal else []
    cur, longest = streaks([(d, n) for d, n, _ in days])
    total = sum(langs.values()) or 1
    return dict(repos=u['public_repos'], followers=u['followers'], stars=sum(r['stargazers_count'] for r in own),
                contributions=cal['totalContributions'] if cal else None, current=cur, longest=longest, days=days,
                langs=[(k, v / total) for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:5]], quests=quests)


# ---------- drawing helpers ----------

def text(c, x, y, s, size=14, fill='ink', weight=400, anchor='start', font=MONO, cls='', delay=None, extra=''):
    st = f' style="animation-delay:{delay:.2f}s"' if delay is not None else ''
    cl = f' class="{cls}"' if cls else ''
    return (f'<text x="{x}" y="{y}" fill="{c.get(fill, fill)}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}"{cl}{st} {extra}>{html.escape(str(s))}</text>')


def cell(x, y, size, color, delay=None, rx=2):
    if delay is None:
        return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" fill="{color}"/>'
    # transform-box keeps the scale-in centred on each square
    return (f'<rect class="px" x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" fill="{color}" '
            f'style="animation-delay:{delay:.2f}s;transform-box:fill-box;transform-origin:center"/>')


def frame(c, w, h, title, desc):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">',
            f'<title id="t">{html.escape(title)}</title><desc id="d">{html.escape(desc)}</desc>', STYLE,
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{c["bg"]}" stroke="{c["line"]}"/>']


def header(c, left, right):
    return [f'<circle class="pulse" cx="30" cy="30" r="4" fill="{c["accent"]}"/>', text(c, 44, 35, left, 13, weight=700),
            text(c, 932, 35, right, 11, 'muted', anchor='end'), f'<path d="M24 52 H936" stroke="{c["line"]}"/>']


def ago(iso):
    d = (TODAY - dt.date.fromisoformat(iso)).days
    return 'today' if d < 1 else f'{d}d ago' if d < 45 else f'{d // 30}mo ago' if d < 365 else f'{d // 365}y ago'


def level(n, peak):
    return 0 if n <= 0 else min(4, 1 + int(3 * n / max(peak, 1)))


# ---------- sections ----------

GLYPHS = '.:-=+*o#%@'


def render_portrait(c, avatar):
    """ASCII knight on a loop: a glint sweeps the armour, the blade flickers, embers rise, a ring turns."""
    a, ox, oy, sx, sy = [], 42, 82, 6, 7.2
    w, h = len(avatar[0]) * sx, len(avatar) * sy
    cx, cy = ox + w / 2, oy + h / 2
    a.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="{c["line"]}" stroke-dasharray="2 8">'
             f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="60s" repeatCount="indefinite"/></circle>')
    # the glint: a bright diagonal band in the fill gradient, slid across forever
    a.append(f'<defs><linearGradient id="glint" gradientUnits="userSpaceOnUse" x1="{ox}" y1="{oy}" x2="{ox + w}" y2="{oy + h}">'
             f'<stop offset="0" stop-color="{c["soft"]}"/><stop offset=".44" stop-color="{c["soft"]}"/><stop offset=".5" stop-color="{c["shine"]}"/>'
             f'<stop offset=".56" stop-color="{c["soft"]}"/><stop offset="1" stop-color="{c["soft"]}"/>'
             f'<animateTransform attributeName="gradientTransform" type="translate" values="-{w} -{h};{w} {h};{w} {h}" keyTimes="0;.7;1" dur="5s" repeatCount="indefinite"/>'
             f'</linearGradient></defs>')
    body, blade = [], []
    rnd = random.Random(3)
    for y, row in enumerate(avatar):
        for x, (v, red) in enumerate(row):
            if not v:
                continue
            ch = html.escape(GLYPHS[min(9, v * 10 // 101)])
            px, py = round(ox + x * sx, 1), round(oy + y * sy, 1)
            if red:
                d = rnd.uniform(0, 1.8)
                blade.append(f'<text x="{px}" y="{py}" opacity="{0.45 + v / 200:.2f}">{ch}<animate attributeName="opacity" '
                             f'values="{0.45 + v / 200:.2f};.15;{0.45 + v / 200:.2f}" dur="1.8s" begin="-{d:.2f}s" repeatCount="indefinite"/></text>')
            else:
                body.append(f'<text x="{px}" y="{py}" opacity="{0.12 + 0.88 * (v / 100) ** 1.2:.2f}">{ch}</text>')
    font = f'font-family="{MONO}" font-size="9" text-anchor="middle"'
    a.append(f'<g fill="url(#glint)" {font}>' + ''.join(body) + '</g>')
    a.append(f'<g fill="{c["accent"]}" {font}>' + ''.join(blade) + '</g>')
    # embers drifting up off the blade, looping
    rnd = random.Random(7)
    for _ in range(16):
        ex, ey, dur = ox + rnd.uniform(10, 150), oy + rnd.uniform(150, 280), rnd.uniform(3.5, 7)
        a.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{rnd.choice([1, 1.3, 1.8])}" fill="{c["accent"]}" opacity="0">'
                 f'<animate attributeName="opacity" values="0;.9;0" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;{rnd.uniform(-12, 12):.0f} -{rnd.uniform(70, 140):.0f}" '
                 f'dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></circle>')
    # figure plate, like a museum print
    for x1, y1, x2, y2 in [(30, 72, 62, 72), (30, 72, 30, 92), (392, 72, 360, 72), (392, 72, 392, 92),
                           (30, 384, 62, 384), (30, 384, 30, 364), (392, 384, 360, 384), (392, 384, 392, 364)]:
        a.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c["muted"]}"/>')
    a.append(text(c, 40, 92, 'FIG. 01', 10, 'muted'))
    a.append(text(c, 382, 376, 'KNEEL. RISE. SHIP.', 10, 'muted', anchor='end'))
    return a


def render_top(c, avatar):
    a = frame(c, 960, 420, 'Aniket Singh — The Oath', 'Backend and AI/ML engineer. Animated ASCII knight and a name built from contribution squares.')
    a += header(c, 'THE OATH', f'SWORN RECORD / @{USER.upper()}')
    a += render_portrait(c, avatar)
    a.append(f'<path d="M414 72 V396" stroke="{c["line"]}"/>')
    a.append(text(c, 440, 88, '01 / THE KNIGHT', 11, 'muted', 700))
    # name in contribution squares, lit column by column
    nx, ny, s, cols = 440, 100, 13, 38
    rnd = random.Random(43210)
    for line_no, word in enumerate(NAME):
        lit = set()
        for i, ch in enumerate(word):
            for r, bits in enumerate(FONT[ch]):
                for k, b in enumerate(bits):
                    if b == '#':
                        lit.add((i * 6 + k, r))
        top = ny + line_no * (7 * s + 14)
        for col in range(cols):
            for r in range(7):
                x, y = nx + col * s, top + r * s
                if (col, r) in lit:
                    a.append(cell(x, y, s - 3, c['levels'][rnd.choice([4, 4, 3])], 0.6 + line_no * 0.8 + col * 0.035))
                else:
                    a.append(cell(x, y, s - 3, c['faint']))
    a.append(text(c, 440, 330, 'I forge systems to understand them.', 20, weight=700, font=SANS, cls='fade', delay=2.2))
    a.append(text(c, 440, 354, 'Backend @ FC Mobile Forum  ·  AI / ML  ·  Full stack', 13, 'soft', font=SANS, cls='fade', delay=2.5))
    a.append(text(c, 440, 377, 'Edge infra for 550K+ monthly users, ML systems, clean product.', 12, 'muted', cls='fade', delay=2.7))
    a.append(f'<path d="M24 396 H936" stroke="{c["line"]}"/>')
    a.append(f'<circle class="pulse" cx="822" cy="408" r="3.5" fill="{c["accent"]}"/>')
    a.append(text(c, 834, 412, 'OPEN TO QUESTS', 10, 'soft', 700))
    a.append(text(c, 28, 412, '02 / QUESTS UNDERTAKEN', 10, 'muted', 700))
    return ''.join(a) + '</svg>'


def render_quest(c, idx, q, stats):
    key, title, sub, tags, _link, repo, metric = q
    a = frame(c, 960, 132, f'Quest {ROMAN[idx]} — {title}', sub)
    a.append(f'<path d="M24 22 V110" stroke="{c["line"]}" stroke-width="2" class="fade"/>')
    a.append(text(c, 40, 36, f'QUEST {ROMAN[idx]}', 11, 'muted', 700, cls='fade', delay=0.1))
    a.append(text(c, 40, 66, title, 26, weight=800, font=SANS, cls='fade', delay=0.2))
    a.append(text(c, 40, 88, sub, 13, 'soft', cls='fade', delay=0.35))
    x = 40
    for i, t in enumerate(tags):
        w = len(t) * 7 + 16
        a.append(f'<g class="fade" style="animation-delay:{0.5 + i * 0.08:.2f}s"><rect x="{x}" y="98" width="{w}" height="20" rx="10" '
                 f'fill="none" stroke="{c["line"]}"/>{text(c, x + w / 2, 112, t, 11, "muted", anchor="middle")}</g>')
        x += w + 6
    if metric:
        a.append(text(c, 932, 72, metric[0], 40, 'ink', 800, 'end', SANS, 'fade', 0.4))
        a.append(text(c, 932, 96, metric[1], 11, 'muted', anchor='end', cls='fade', delay=0.6))
    elif stats:
        weeks = stats['weeks'][-52:]
        peak = max(weeks) or 1
        a.append(text(c, 932, 36, 'FORGE ACTIVITY · 52 WEEKS', 10, 'muted', anchor='end'))
        for i, n in enumerate(weeks):
            a.append(cell(608 + i * 6.25, 50, 5, c['levels'][level(n, peak)], 0.3 + i * 0.02, 1))
        a.append(text(c, 932, 82, f"{stats['lang']}  ·  ★ {stats['stars']}  ·  forged {ago(stats['pushed'])}", 11, 'soft', anchor='end', cls='fade', delay=1.2))
        a.append(text(c, 932, 112, f'github.com/{USER}/{repo}', 10, 'muted', anchor='end'))
    return ''.join(a) + '</svg>'


def render_bottom(c, d):
    a = frame(c, 960, 352, 'Battle Record', 'Live public GitHub stats, refreshed daily.')
    a += header(c, 'BATTLE RECORD', f'TEMPERED {TODAY.isoformat()} UTC')
    tiles = [(d['repos'], 'ARMS FORGED'), (d['stars'], 'HONOURS'), (d['followers'], 'SWORN ALLIES'),
             (d['contributions'] if d['contributions'] is not None else '-', 'BLOWS STRUCK · 1Y'),
             (f"{d['current']}d", 'CURRENT STREAK'), (f"{d['longest']}d", 'LONGEST STREAK')]
    for i, (v, label) in enumerate(tiles):
        x = 40 + i * 150
        a.append(text(c, x, 98, v, 30, 'ink', 800, font=SANS, cls='fade', delay=0.1 + i * 0.1))
        a.append(text(c, x, 118, label, 10, 'muted', cls='fade', delay=0.2 + i * 0.1))
    a.append(f'<path d="M24 140 H936" stroke="{c["line"]}" stroke-dasharray="2 4"/>')
    # contribution calendar, weeks light up left to right
    lv = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
    days = d['days'][-371:]
    if days:
        first_wd = (dt.date.fromisoformat(days[0][0]).weekday() + 1) % 7  # Sunday = 0, like GitHub
        for i, (_, _, lvl) in enumerate(days):
            w, r = divmod(i + first_wd, 7)
            a.append(cell(40 + w * 13, 160 + r * 13, 11, c['levels'][lv.get(lvl, 0)], 0.3 + w * 0.025))
    else:
        a.append(text(c, 40, 210, 'calendar unavailable this run', 12, 'muted'))
    # disciplines (languages by bytes)
    a.append(text(c, 760, 168, 'DISCIPLINES', 10, 'muted'))
    colors = [c['ink'], c['soft'], c['muted'], c['levels'][2], c['levels'][1]]
    for i, (name, share) in enumerate(d['langs']):
        y = 190 + i * 22
        a.append(text(c, 760, y, name, 11, 'soft'))
        a.append(text(c, 932, y, f'{share * 100:.0f}%', 11, 'muted', anchor='end'))
        a.append(f'<rect x="760" y="{y + 5}" width="172" height="3" rx="1.5" fill="{c["faint"]}"/>')
        a.append(f'<rect class="fade" style="animation-delay:{0.6 + i * 0.1:.2f}s" x="760" y="{y + 5}" width="{max(2, 172 * share):.1f}" height="3" rx="1.5" fill="{colors[i]}"/>')
    a.append(text(c, 40, 328, 'Regenerated every day by GitHub Actions from public GitHub data.', 10, 'muted'))
    a.append(text(c, 830, 328, 'less', 10, 'muted', anchor='end'))
    for i in range(5):
        a.append(cell(836 + i * 14, 318, 11, c['levels'][i]))
    a.append(text(c, 908, 328, 'more', 10, 'muted'))
    return ''.join(a) + '</svg>'


def main():
    avatar = json.loads((ASSETS / 'avatar.json').read_text())
    d = get_data()
    for theme, c in PALETTES.items():
        (ASSETS / f'oath-top-{theme}.svg').write_text(render_top(c, avatar), encoding='utf-8')
        for i, q in enumerate(QUESTS):
            (ASSETS / f'oath-{q[0]}-{theme}.svg').write_text(render_quest(c, i, q, d['quests'].get(q[0])), encoding='utf-8')
        (ASSETS / f'oath-bottom-{theme}.svg').write_text(render_bottom(c, d), encoding='utf-8')
    stats = {k: v for k, v in d.items() if k not in ('days', 'quests')}
    (ASSETS / 'stats.json').write_text(json.dumps(stats | {'as_of': TODAY.isoformat()}, indent=2))
    print('forged', json.dumps(stats))


if __name__ == '__main__':
    main()
