"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-9-5-' + digest[:8]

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
assert len(names)==7
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\Large\bfseries 9.5 — Phương trình tuyến tính}', r'\textbf{9.5 — Phương trình tuyến tính}')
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

theory, exercises = body.split('\\section*{9.5 — Bài tập}', 1)
project_title = 'Dự án ứng dụng — Đi lên hay đi xuống nhanh hơn?'
exercises, project = exercises.split(r'\section*{' + project_title + '}', 1)
contexts={}
for m in re.finditer(r'\\bt\{(\d+)\}',exercises):
    end=re.search(r'\\(?:bt|group)\{',exercises[m.end():])
    contexts[int(m[1])]=exercises[m.end():m.end()+end.start() if end else len(exercises)].strip()
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)(?: — [^}]*)?\}', exercises))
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
    # Attach referenced formulas and shared circuits so the exercise is self-contained.
    if 1 <= number <= 4:
        prompt += r'\par\textit{Dạng (1).} $dy/dx+P(x)y=Q(x)$.'
    if number in (31,32):
        image = re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/fig04\.png\}.*?\\end\{center\}', theory, re.S)
        assert image
        prompt += r'\par $L\,dI/dt+RI=E(t)$.' + '\n\n' + image.group(0)
    if number == 34:
        image = re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/ex33\.png\}.*?\\end\{center\}', contexts[33], re.S)
        assert image
        prompt += r'\par $R\,dQ/dt+Q/C=E(t)$, $I=dQ/dt$.' + '\n\n' + image.group(0)
    if number == 36:
        prompt += r'\par\textit{Mô hình ở Bài 35.} $dP/dt=k(M-P)$, $k>0$.'
    if number == 40:
        prompt += r'\par\textit{Biểu thức ở Bài 39(a).} $v=(mg/c)(1-e^{-ct/m})$, $c>0$.'
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,43))
assert len(re.findall(r'\\ex\{', theory)) == 5
project_tokens = list(re.finditer(r'\\prj\{(\d+)\}', project))
assert [int(m[1]) for m in project_tokens] == [1,2,3,4,5]
intro = project[:project_tokens[0].start()]
for i,m in enumerate(project_tokens):
    n=int(m[1])
    fragment=project[m.end():project_tokens[i+1].start() if i+1<len(project_tokens) else len(project)].strip()
    title='Dự án ứng dụng — Bài '+str(n)
    prompt=r'\textbf{'+project_title+r' — Bài '+str(n)+r'}'+'\n\n'+intro+'\n\n'+fragment
    if n >= 2:
        prompt += r'\par\textit{Dữ kiện từ Câu 1.} $m\\frac{dv}{dt}=-pv-mg$, $v(0)=v_0$, $y(0)=0$; $v(t)=(v_0+mg/p)e^{-pt/m}-mg/p$.'
    if n >= 3:
        prompt += r'\par\textit{Công thức ở Câu 2.} $y(t)=(v_0+mg/p)(m/p)(1-e^{-pt/m})-mgt/p$.'
    if n == 4:
        prompt += r'\par\textit{Dữ kiện Câu 3.} $m=1\,\mathrm{kg}$, $v_0=20\,\mathrm{m/s}$, $p=0.1\,\mathrm{kg/s}$.'
    if n == 5:
        prompt += r'\par\textit{Công thức ở Câu 3.} $t_1=(m/p)\ln((mg+pv_0)/(mg))$.'
    records.append({'number':42+n,'title':title,'content':html(prompt)})
entry = {'bookKey':'stewart-9','sectionKey':'9-5','title':'9.5. Phương trình tuyến tính','contentFormat':'html-latex','content':html(theory)+'<h1>9.5. Bài tập</h1>\n','sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':7,'exampleCount':5,'lastExercise':42,'projectExerciseCount':5,'note':'Nội dung từ gói TeX §9.5; 7 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-9-5.json',entry),('data/books/exercises/stewart-9-5.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-9-4-156b5986)', 'stewart-9-4-156b5986|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'9-3','9-4'].map", "'9-3','9-4','9-5'].map"))
print(key,len(records),'questions',len(names),'images')

