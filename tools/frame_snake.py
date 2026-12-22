"""Puts the day's contribution snake onto the table.

    python tools/frame_snake.py snake.svg out-folder

With no public contributions there is nothing to eat, so a plain plank is used instead of an empty grid.
"""
import re, sys
from pathlib import Path

snake, out = Path(sys.argv[1]).read_text(encoding='utf-8'), Path(sys.argv[2])
assets = Path(__file__).resolve().parent.parent / 'assets'
view = re.search(r'viewBox="([-\d. ]+)"', snake)[1]
inner = snake[snake.index('>', snake.index('<svg')) + 1:snake.rindex('</svg>')]
fed = re.search(r'class="c \w+"', snake)     # snk gives a cell a second class only when it holds contributions

for size in ('wide', 'narrow'):
    if fed:
        page, n = re.subn(r'<!--SNAKE (.*?)-->', lambda m: f'<svg {m[1]} viewBox="{view}">{inner}</svg>', (assets / f'snake-frame-{size}.svg').read_text(encoding='utf-8'))
        assert n == 1, 'the frame has no place for the snake'
    else:
        page = (assets / f'snake-none-{size}.svg').read_text(encoding='utf-8')
    (out / f'snake-table-{size}.svg').write_text(page, encoding='utf-8')
print('snake on the table' if fed else 'no public contributions yet, so a plain plank')
