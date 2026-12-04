"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-11-plus-' + digest[:8]

manifest_path = root / 'data/books/asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
assets = root / 'data/books/assets' / key
assets.mkdir(parents=True, exist_ok=True)
names = []
package=zipfile.ZipFile(sys.argv[2])
assert package.read(source.name)==source.read_bytes(), 'TeX/package mismatch'
for path in package.namelist():
    if not re.fullmatch(r'assets/[a-z0-9_]+\.png',path): continue
    name=pathlib.PurePosixPath(path).name
    data=package.read(path)
    (assets/name).write_bytes(data)
    names.append(name)
    manifest[key+'/'+name]={'file':key+'/'+name,'mime':'image/png','sha256':hashlib.sha256(data).hexdigest()}
assert len(names)==6
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\Large\bfseries Bài toán nâng cao — Problems Plus}', r'\textbf{Bài toán nâng cao — Problems Plus}')
body = re.sub(r'\\begin\{minipage\}(?:\[t\])?\{\\linewidth\}|\\end\{minipage\}|\\Needspace\{[^}]+\}|\\(?:clearpage|noindent|nopagebreak\[4\])', '', body)
figure = re.compile(r'\\fig(?:\[[^]]*\])?\{([^}]+)\}\{')
while match := figure.search(body):
    depth, end = 1, match.end()
    while depth:
        depth += (body[end] == '{') - (body[end] == '}')
        end += 1
    name = match[1] + '.png'
    assert name in names
    caption = body[match.end():end-1]
    replacement = '\\begin{center}\\includegraphics{' + key + '/' + name + '}\\\\ ' + caption + '\\end{center}'
    body = body[:match.start()] + replacement + body[end:]

def html(tex):
    tex = re.sub(r'\\ex\{(\d+)\}', r'\n\n\\textbf{Ví dụ \1.} ', tex)
    tex = tex.replace('\\sol', r'\textit{Lời giải.} ')
    tex = re.sub(r'\\group\{([^}]+)\}', r'\n\n\\textbf{\1}\n\n', tex)
    result = subprocess.run(['pandoc', '-f', 'latex', '-t', 'html', '--mathjax', '--wrap=none'], input=tex, text=True, capture_output=True, check=True)
    assert not result.stderr, result.stderr
    output = result.stdout
    for name in names:
        output = output.replace('src="' + key + '/' + name + '"', 'src="/api/data?resource=book_asset&amp;asset=' + key + '/' + name + '"')
    return output

first = body.index(r'\bt{1}')
theory, exercises = body[:first], body[first:]
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)\}', exercises))
records, shared, bounds = [], '', (0, 0)
for index, token in enumerate(tokens):
    fragment = exercises[token.end():tokens[index+1].start() if index+1 < len(tokens) else len(exercises)].strip()
    if token[2]:
        bounds, shared = (int(token[2]), int(token[3])), fragment
        continue
    number = int(token[1])
    prompt = '\\textbf{' + str(number) + '.}\n\n'
    if bounds[0] <= number <= bounds[1]:
        prompt += '\\textit{Yêu cầu chung (' + str(bounds[0]) + '–' + str(bounds[1]) + '):} ' + shared + '\n\n'
    prompt += fragment
    if number in (6,7):
        prompt += r'\par\textit{Công thức Bài toán 5(a):} $\arctan x-\arctan y=\arctan((x-y)/(1+xy))$ nếu $xy\ne-1$ và vế trái thuộc $(-\pi/2,\pi/2)$.'
    if number == 18:
        prompt += r'\par\textit{Công thức tổng hữu hạn (11.2.3):} $\sum_{j=0}^{m-1}ar^j=a(1-r^m)/(1-r)$ với $r\ne1$.'
    records.append({'number': number, 'content': html(prompt), 'sourceTex':fragment})
assert [r['number'] for r in records] == list(range(1,25))

for record in records: record.pop('sourceTex',None)
entry = {'bookKey':'stewart-9','sectionKey':'11-plus','title':'Bài tập nâng cao','contentFormat':'html-latex','content':html(theory.replace(r'\section*{Bài toán}',''))+'<h1>Bài toán</h1>\n','sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':6,'exampleCount':1,'lastExercise':24,'note':'Nội dung từ gói TeX Chương 11; 6 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-11-plus.json',entry),('data/books/exercises/stewart-11-plus.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-11-11-248e4ce2)', 'stewart-11-11-248e4ce2|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
s=target.read_text().replace("'11-review'].map", "'11-review','11-plus'].map")
s=s.replace("'9-plus','10-plus'].includes", "'9-plus','10-plus','11-plus'].includes")
target.write_text(s)
print(key,len(records),'exercises',len(names),'images')
