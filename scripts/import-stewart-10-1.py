"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-10-1-' + digest[:8]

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
assert len(names)==37
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\Large\bfseries §10.1 — Đường cong được xác định bởi phương trình tham số}', r'\textbf{§10.1 — Đường cong được xác định bởi phương trình tham số}')
body = re.sub(r'\\begin\{minipage\}(?:\[t\])?\{\\linewidth\}|\\end\{minipage\}|\\Needspace\{\d+\\baselineskip\}|\\(?:clearpage|noindent|nopagebreak\[4\])', '', body)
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

theory, exercises = body.split('\\section*{§10.1 — Bài tập}', 1)
project_title = 'Dự án khám phá — Đường tròn lăn quanh đường tròn'
exercises, project = exercises.split(r'\section*{' + project_title + '}', 1)
contexts={}
for m in re.finditer(r'\\bt\{(\d+)\}',exercises):
    end=re.search(r'\\(?:bt|group)\{',exercises[m.end():])
    contexts[int(m[1])]=exercises[m.end():m.end()+end.start() if end else len(exercises)].strip()
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)(?:\.[^}]*| — [^}]*)?\}', exercises))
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
    if number in [35,36,38,42,43,44,56,58,59,60,61,62,63,64]:
        prompt += r"\textit{Dùng công cụ vẽ đồ thị.} " + "\n\n"
    prompt += fragment
    if number == 38:
        prompt += r'\par\textit{Công thức Bài 37(a).} $x=x_1+(x_2-x_1)t$, $y=y_1+(y_2-y_1)t$, $0\le t\le1$.'
    if number == 42:
        prompt += r'\par\textit{Dữ kiện Ví dụ 2.} Đường tròn bán kính $r$ có $x=r\cos t$, $y=r\sin t$.'
    if number == 48:
        prompt += r'\par\textit{Công thức (1).} $x=r(\theta-\sin\theta)$, $y=r(1-\cos\theta)$.'
        image=re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/f16\.png\}.*?\\end\{center\}',theory,re.S)
        assert image
        prompt += '\n\n'+image.group(0)
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,65))
assert len(re.findall(r'\\ex\{', theory)) == 10
project_tokens = list(re.finditer(r'\\bt\{(\d+)\}', project))
assert [int(m[1]) for m in project_tokens] == [1,2,3,4,5,6]
intro = project[:project_tokens[0].start()]
for i,m in enumerate(project_tokens):
    n=int(m[1])
    fragment=project[m.end():project_tokens[i+1].start() if i+1<len(project_tokens) else len(project)].strip()
    title='Dự án khám phá — Bài '+str(n)
    prompt=r'\textbf{'+project_title+r' — Bài '+str(n)+r'}'+'\n\n'+intro+'\n\n'+fragment
    if n >= 2:
        prompt += r'\par\textit{Dữ kiện dự án.} Với hypocycloid: $x=(a-b)\cos\theta+b\cos((a-b)\theta/b)$, $y=(a-b)\sin\theta-b\sin((a-b)\theta/b)$.'
        image=re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/project\.png\}.*?\\end\{center\}',project,re.S)
        assert image
        prompt += '\n\n'+image.group(0)
    records.append({'number':64+n,'title':title,'content':html(prompt)})
entry = {'bookKey':'stewart-9','sectionKey':'10-1','title':'10.1. Các đường cong xác định bởi phương trình tham số','contentFormat':'html-latex','content':html(theory)+'<h1>10.1. Bài tập</h1>\n','sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':37,'exampleCount':10,'lastExercise':64,'projectExerciseCount':6,'note':'Nội dung từ gói TeX §10.1; 37 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-10-1.json',entry),('data/books/exercises/stewart-10-1.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-9-plus-bb7bf2c3)', 'stewart-9-plus-bb7bf2c3|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'9-review','9-plus'].map", "'9-review','9-plus','10-1'].map"))
print(key,len(records),'questions',len(names),'images')

