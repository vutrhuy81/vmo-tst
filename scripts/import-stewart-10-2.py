"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-10-2-' + digest[:8]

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
assert len(names)==20
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\Large\bfseries §10.2 — Giải tích với đường cong tham số}', r'\textbf{§10.2 — Giải tích với đường cong tham số}')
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

theory, exercises = body.split('\\section*{§10.2 — Bài tập}', 1)
project_title = 'Dự án khám phá — Đường cong Bézier'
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
    if number in [13,14,25,26,27,28,29,30,51,52,53,74]:
        prompt += r'\textit{Dùng công cụ vẽ đồ thị.} ' + '\n\n'
    if number in [43,44,45,46,63,64,67,68,69,70]:
        prompt += r'\textit{Dùng công cụ tính toán.} ' + '\n\n'
    prompt += fragment
    if number == 41:
        prompt += r'\par\textit{Dữ kiện Bài 10.1.49.} $x=r\theta-d\sin\theta$, $y=r-d\cos\theta$, $0\le\theta\le2\pi$.'
    if number == 42:
        prompt += r'\par\textit{Dữ kiện Ví dụ 1.} $x=t^2$, $y=t^3-3t$.'
        image=re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/f01\.png\}.*?\\end\{center\}',theory,re.S)
        assert image
        prompt += '\n\n'+image.group(0)
    if number == 78:
        prompt += r'\par\textit{Công thức 8.2.5.} $S=\int_a^b 2\pi y\sqrt{1+(dy/dx)^2}\,dx$.'
    if number in (80,81):
        prompt += r'\par\textit{Công thức Bài 79.} $\kappa=|\dot x\ddot y-\ddot x\dot y|/(\dot x^2+\dot y^2)^{3/2}$.'
    if number == 82:
        prompt += r'\par\textit{Công thức Bài 80.} $\kappa=|d^2y/dx^2|/[1+(dy/dx)^2]^{3/2}$.'
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,86))
assert len(re.findall(r'\\ex\{', theory)) == 7
project_tokens = list(re.finditer(r'\\bt\{(\d+)\}', project))
assert [int(m[1]) for m in project_tokens] == [1,2,3,4,5]
intro = project[:project_tokens[0].start()]
for i,m in enumerate(project_tokens):
    n=int(m[1])
    fragment=project[m.end():project_tokens[i+1].start() if i+1<len(project_tokens) else len(project)].strip()
    title='Dự án khám phá — Bài '+str(n)
    prompt=r'\textbf{'+project_title+r' — Bài '+str(n)+r'}'+'\n\n'+intro+'\n\n'+fragment
    if n in (2,3):
        prompt += r'\par\textit{Dữ kiện Bài 1.} $P_0(4,1)$, $P_1(28,48)$, $P_2(50,42)$, $P_3(40,5)$.'
    records.append({'number':85+n,'title':title,'content':html(prompt)})
entry = {'bookKey':'stewart-9','sectionKey':'10-2','title':'10.2. Giải tích với các đường cong tham số','contentFormat':'html-latex','content':html(theory)+'<h1>10.2. Bài tập</h1>\n','sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':20,'exampleCount':7,'lastExercise':85,'projectExerciseCount':5,'note':'Nội dung từ gói TeX §10.2; 20 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-10-2.json',entry),('data/books/exercises/stewart-10-2.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-10-1-0acfdde1)', 'stewart-10-1-0acfdde1|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'9-plus','10-1'].map", "'9-plus','10-1','10-2'].map"))
print(key,len(records),'questions',len(names),'images')

