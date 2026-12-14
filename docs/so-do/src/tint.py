"""Nhuộm ảnh chụp giao diện sang tông sage đơn sắc để đặt cạnh slide (giữ nguyên độ phân giải).

    python3 tint.py   ->  ../hinh-demo-sage/*.png
"""
import glob
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'hinh-demo')
OUT = os.path.join(HERE, '..', 'hinh-demo-sage')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
# Chuyển ảnh về thang xám rồi phủ màu sage bằng chế độ multiply: vùng trắng giữ gần trắng,
# chữ đậm thành xanh rêu đậm, mọi màu gốc (navy, cam) về cùng một sắc.
TINT = '#e2ece6'

os.makedirs(OUT, exist_ok=True)
tmp = tempfile.mkdtemp()
for png in sorted(glob.glob(os.path.join(SRC, '*.png'))):
    w, h = map(int, re.findall(r'pixel(?:Width|Height): (\d+)',
                               subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', png],
                                              capture_output=True, text=True).stdout))
    page = os.path.join(tmp, 'p.html')
    with open(page, 'w', encoding='utf-8') as f:
        f.write(f'''<html><body style="margin:0;width:{w}px;height:{h}px;position:relative">
<img src="file://{png}" style="display:block;width:{w}px;height:{h}px;filter:grayscale(1) contrast(1.05)">
<div style="position:absolute;inset:0;background:{TINT};mix-blend-mode:multiply"></div>
</body></html>''')
    out = os.path.join(OUT, os.path.basename(png))
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                    f'--user-data-dir={tmp}/chrome', '--force-device-scale-factor=1',
                    f'--window-size={w},{h}', f'--screenshot={out}', 'file://' + page],
                   capture_output=True, timeout=90)
    print(os.path.basename(out), os.path.exists(out))
