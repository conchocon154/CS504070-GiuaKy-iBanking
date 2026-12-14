"""Renders every SVG in ../diagrams to a 2x PNG with headless Chrome."""
import glob
import os
import re
import subprocess
import tempfile

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
D = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'hinh'))
tmp = tempfile.mkdtemp()

for svg in sorted(glob.glob(os.path.join(D, '*.svg'))):
    src = open(svg, encoding='utf-8').read()
    w, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', src).groups())
    page = os.path.join(tmp, 'p.html')
    with open(page, 'w', encoding='utf-8') as f:
        f.write(f'<html><head><meta charset="utf-8"></head><body style="margin:0">{src}</body></html>')
    png = svg[:-4] + '.png'
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                    f'--user-data-dir={tmp}/chrome', '--force-device-scale-factor=2',
                    f'--window-size={w},{h}', f'--screenshot={png}', 'file://' + page],
                   capture_output=True, timeout=90)
    print(os.path.basename(png), os.path.exists(png))
