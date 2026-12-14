"""Import Chapter 15 Problems Plus from the supplied LaTeX package."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parent.parent
source = Path(sys.argv[1])
source_bytes = source.read_bytes()
with zipfile.ZipFile(sys.argv[2]) as package:
    assert package.read(source.name) == source_bytes
    assert not any(name.startswith('assets/') for name in package.namelist())

body = source_bytes.decode().split(r'\begin{document}', 1)[1].split(r'\end{document}', 1)[0]
parts = re.split(r'\\bt\{(\d+)\}', body)
assert list(map(int, parts[1::2])) == list(range(1, 14))


def html(tex):
    result = subprocess.run(
        ['pandoc', '-f', 'latex', '-t', 'html', '--mathjax', '--wrap=none'],
        input=tex, text=True, capture_output=True, check=True,
    )
    assert not result.stderr, result.stderr
    return result.stdout


records = []
for number, fragment in zip(parts[1::2], parts[2::2]):
    prompt = r'\textbf{' + number + '.}\n\n' + fragment.strip()
    if number == '6':
        prompt += '\n\n' + r'\textit{Dữ kiện Bài 5:} $\displaystyle\int_0^1\int_0^1\frac{1}{1-xy}\,dx\,dy=\sum_{n=1}^{\infty}\frac{1}{n^2}$.'
    records.append({'number': int(number), 'content': html(prompt)})

entry = {
    'bookKey': 'stewart-9',
    'sectionKey': '15-plus',
    'title': 'Bài tập nâng cao',
    'contentFormat': 'html-latex',
    'content': html(parts[0]) + '<h1>Bài toán</h1>\n',
    'sourceInfo': {
        'filename': source.name,
        'sha256': hashlib.sha256(source_bytes).hexdigest(),
        'assetCount': 0,
        'exampleCount': 0,
        'lastExercise': len(records),
    },
}
books = root / 'data/books'
for path, value in [('imports', entry), ('exercises', {'exercises': records})]:
    (books / path / 'stewart-15-plus.json').write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
(books / 'sources' / source.name).write_bytes(source_bytes)
