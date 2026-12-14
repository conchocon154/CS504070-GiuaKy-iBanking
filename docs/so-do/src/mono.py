"""Tạo bản đơn sắc của các sơ đồ cho bộ slide: thay màu trong SVG rồi xuất PNG.

    python3 mono.py          # thang xám  -> ../hinh-mono
    python3 mono.py sage     # xanh xám dịu mắt -> ../hinh-sage
(chạy sau diagrams.py)
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'hinh')
PALETTE = sys.argv[1] if len(sys.argv) > 1 else 'gray'
OUT = os.path.join(HERE, '..', 'hinh-mono' if PALETTE == 'gray' else 'hinh-' + PALETTE)
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

GRAY = {
    '#26374a': '#27272a', '#0b3c8c': '#27272a', '#2f7d4f': '#52525b',
    '#eef4fb': '#f4f4f5', '#d5e3f2': '#e4e4e7', '#f3f7fc': '#fafafa', '#fbfdff': '#fafafa',
    '#dbe7f4': '#e4e4e7', '#dfe9f8': '#e4e4e7', '#e3f1e8': '#e4e4e7', '#dff3e7': '#e4e4e7',
    '#fbe3e1': '#d4d4d8', '#eef0f3': '#f4f4f5', '#fff7e6': '#f4f4f5',
    '#c9d9ea': '#d4d4d8', '#b7cbe0': '#a1a1aa', '#f8fafd': '#fafafa',
}

SAGE = {
    '#26374a': '#1e3a32', '#0b3c8c': '#1e3a32', '#2f7d4f': '#2f6b5a',
    '#eef4fb': '#eef3f0', '#d5e3f2': '#d5e1da', '#f3f7fc': '#f6f9f7', '#fbfdff': '#f6f9f7',
    '#dbe7f4': '#dce7e1', '#dfe9f8': '#dce7e1', '#e3f1e8': '#dce7e1', '#dff3e7': '#dce7e1',
    '#fbe3e1': '#c9d6ce', '#eef0f3': '#eef3f0', '#fff7e6': '#eef3f0',
    '#c9d9ea': '#c9d6ce', '#b7cbe0': '#a9bdb4', '#f8fafd': '#f6f9f7', '#ffffff': '#fbfcfb',
}
if PALETTE == 'sage':
    GRAY = SAGE
os.makedirs(OUT, exist_ok=True)
tmp = tempfile.mkdtemp()
for svg in sorted(glob.glob(os.path.join(SRC, '0*.svg'))):
    src = open(svg, encoding='utf-8').read()
    src = re.sub(r'#[0-9a-fA-F]{6}\b', lambda m: GRAY.get(m.group(0).lower(), m.group(0)), src)
    name = os.path.basename(svg)
    open(os.path.join(OUT, name), 'w', encoding='utf-8').write(src)
    w, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', src).groups())
    page = os.path.join(tmp, 'p.html')
    open(page, 'w', encoding='utf-8').write(
        f'<html><head><meta charset="utf-8"></head><body style="margin:0">{src}</body></html>')
    png = os.path.join(OUT, name[:-4] + '.png')
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                    f'--user-data-dir={tmp}/chrome', '--force-device-scale-factor=2',
                    f'--window-size={w},{h}', f'--screenshot={png}', 'file://' + page],
                   capture_output=True, timeout=90)
    print(os.path.basename(png), os.path.exists(png))
