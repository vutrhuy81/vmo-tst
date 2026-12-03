"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-11-6-' + digest[:8]

manifest_path = root / 'data/books/asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
assets = root / 'data/books/assets' / key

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
assert len(names)==0
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\LARGE\bfseries §11.6 — Các tiêu chuẩn tỷ số và căn}', r'\textbf{§11.6 — Các tiêu chuẩn tỷ số và căn}')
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

# Preserve original images in tables, which use direct includegraphics instead of fig.
body = re.sub(r'(\\includegraphics(?:\[[^]]*\])?\{)assets/([a-z0-9_]+\.png)\}', lambda m:m[1]+key+'/'+m[2]+'}', body)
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

theory, exercises = body.split('\\section*{§11.6 — Bài tập}', 1)
contexts={}
for m in re.finditer(r'\\bt\{(\d+)(?: \[[^\]]+\])?\}',exercises):
    end=re.search(r'\\(?:bt|group)\{',exercises[m.end():])
    contexts[int(m[1])]=exercises[m.end():m.end()+end.start() if end else len(exercises)].strip()
tokens = list(re.finditer(r'\\bt\{(\d+)(?: \[[^\]]+\])?\}|\\group\{(\d+)[–−-](\d+)(?:\.[^}]*| — [^}]*| \[[^\]]+\])?\}', exercises))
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
    if number in (43,44):
        prompt += r'\par\textit{Kết quả Bài 42:} Với $r_n=a_{n+1}/a_n$ và $L=\lim r_n<1$, nếu $r_n$ giảm và $r_{n+1}<1$ thì $R_n\le a_{n+1}/(1-r_{n+1})$; nếu $r_n$ tăng thì $R_n\le a_{n+1}/(1-L)$.'
    if number == 45:
        prompt += r'\par\textit{Phát biểu tiêu chuẩn căn:} Với $L=\lim_{n\to\infty}\sqrt[n]{|a_n|}$, nếu $L<1$ thì chuỗi hội tụ tuyệt đối; nếu $L>1$ hoặc $L=\infty$ thì phân kỳ; nếu $L=1$ thì tiêu chuẩn không cho kết luận.'
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,47))
assert len(re.findall(r'\\ex\{', theory)) == 5
entry = {'bookKey':'stewart-9','sectionKey':'11-6','title':'11.6. Các tiêu chuẩn tỷ số và căn','contentFormat':'html-latex','content':html(theory)+'<h1>11.6. Bài tập</h1>\n'+html(exercises[:tokens[0].start()]),'sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':0,'exampleCount':5,'lastExercise':46,'note':'Nội dung từ gói TeX §11.6; gói nguồn không có ảnh và không tham chiếu ảnh.'}}
for path,value in [('data/books/imports/stewart-11-6.json',entry),('data/books/exercises/stewart-11-6.json',{'exercises':records})]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'11-4','11-5'].map", "'11-4','11-5','11-6'].map"))
print(key,len(records),'questions',len(names),'images')

