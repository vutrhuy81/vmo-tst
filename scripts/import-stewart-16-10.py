"""Import the §16.10 summary from the combined Chapter 16 review package."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

books = Path(__file__).resolve().parents[1] / 'data/books'
filename = 'Stewart_Ch16_Review_VI.tex'
with ZipFile(sys.argv[1]) as package:
    source = package.read(filename)
    summary = source.decode().split(r'\section*{§16.10 — Tổng kết}', 1)[1]
    summary = r'\section*{§16.10 — Tổng kết}' + summary.split(r'\section*{Ôn tập Chương 16}', 1)[0]
    digest = hashlib.sha256(source).hexdigest()
    asset_key = 'stewart-16-10-' + digest[:8]
    names = re.findall(r'\{assets/(sum\d+\.png)\}', summary)
    assert names == [f'sum{number:02d}.png' for number in range(1, 6)]
    images = {name: package.read(f'assets/{name}') for name in names}

content = subprocess.run(
    ['pandoc', '-f', 'latex', '-t', 'html', '--mathjax', '--wrap=none'],
    input=summary, text=True, check=True, capture_output=True,
).stdout

manifest_path = books / 'asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
asset_dir = books / 'assets' / asset_key
asset_dir.mkdir(parents=True, exist_ok=True)
for name, image in images.items():
    asset = f'{asset_key}/{name}'
    source_attribute = f'src="assets/{name}"'
    assert content.count(source_attribute) == 1
    content = content.replace(source_attribute, f'src="/api/data?resource=book_asset&amp;asset={asset}"')
    (asset_dir / name).write_bytes(image)
    manifest[asset] = {'file': asset, 'mime': 'image/png', 'sha256': hashlib.sha256(image).hexdigest()}

entry = {
    'bookKey': 'stewart-9',
    'sectionKey': '16-10',
    'title': '16.10. Tổng kết',
    'contentFormat': 'html-latex',
    'content': content,
    'sourceInfo': {'filename': filename, 'sha256': digest, 'assetCount': len(images)},
}
for path, value in [
    (manifest_path, manifest),
    (books / 'imports/stewart-16-10.json', entry),
    (books / 'exercises/stewart-16-10.json', {'exercises': []}),
]:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

(books / 'sources' / filename).write_bytes(source)
print(asset_key)
