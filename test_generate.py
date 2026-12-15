"""Run: python test_generate.py (no network)."""
from generate import FONT, NAME, PALETTES, QUESTS, render_bottom, render_quest, render_top, streaks

d = lambda *ns: [(f'2026-01-{i + 1:02d}', n) for i, n in enumerate(ns)]
assert streaks(d()) == (0, 0)
assert streaks(d(1, 1, 0, 1, 1, 1)) == (3, 3)
assert streaks(d(1, 1, 1, 0)) == (3, 3)          # today still empty: streak survives
assert streaks(d(1, 0, 0)) == (0, 1)             # missed yesterday: streak broken
assert streaks(d(0, 1, 1, 1, 1, 0, 1)) == (1, 4)
assert all(ch in FONT for word in NAME for ch in word)

c = PALETTES['dark']
fake = dict(repos=3, followers=1, stars=2, contributions=None, current=0, longest=0, days=[], langs=[('Python', 1.0)], quests={})
for svg in [render_top(c, [[[50, 0], [0, 0]], [[80, 1], [10, 0]]]), render_bottom(c, fake)] + [render_quest(c, i, q, None) for i, q in enumerate(QUESTS)]:
    assert svg.startswith('<svg') and svg.endswith('</svg>')
print('ok')
