"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-16-4-' + digest[:8]

manifest_path = root / 'data/books/asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
assets = root / 'data/books/assets' / key
assets.mkdir(parents=True, exist_ok=True)
names = []
package=zipfile.ZipFile(sys.argv[2])
assert package.read(source.name)==source.read_bytes(), 'TeX/package mismatch'
for path in package.namelist():
    if not re.fullmatch(r'assets/[A-Za-z0-9_]+\.png',path): continue
    name=pathlib.PurePosixPath(path).name.lower()
    data=package.read(path)
    (assets/name).write_bytes(data)
    names.append(name)
    manifest[key+'/'+name]={'file':key+'/'+name,'mime':'image/png','sha256':hashlib.sha256(data).hexdigest()}
assert len(names)==13
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = re.sub(r'\\begin\{minipage\}(?:\[t\])?\{\\linewidth\}|\\end\{minipage\}|\\Needspace\{[^}]+\}|\\(?:clearpage|noindent|nopagebreak\[4\])', '', body)
figure = re.compile(r'\\fig(?:\[[^]]*\])?\{([^}]+)\}\{')
while match := figure.search(body):
    depth, end = 1, match.end()
    while depth:
        depth += (body[end] == '{') - (body[end] == '}')
        end += 1
    name = match[1].lower() + '.png'
    assert name in names
    caption = body[match.end():end-1]
    replacement = '\\begin{center}\\includegraphics{' + key + '/' + name + '}\\\\ ' + caption + '\\end{center}'
    body = body[:match.start()] + replacement + body[end:]

# Preserve original images in tables, which use direct includegraphics instead of fig.
body = re.sub(r'(\\includegraphics(?:\[[^]]*\])?\{)assets/([A-Za-z0-9_]+\.png)\}', lambda m:m[1]+key+'/'+m[2].lower()+'}', body)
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

theory, exercises = body.split('\\subsection*{Bài tập §16.4}', 1)
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)(?: — [^}]*)?', exercises))
records, shared, bounds = [], '', (0, 0)
for index, token in enumerate(tokens):
    end=tokens[index+1].start() if index+1<len(tokens) else len(exercises)
    fragment=exercises[token.end():end].strip()
    if token[2]:
        depth,pos=1,token.end()
        while depth:
            depth+=(exercises[pos]=='{')-(exercises[pos]=='}')
            pos+=1
        shared=exercises[pos:end].strip()
        bounds=(int(token[2]),int(token[3]))
        continue
    number = int(token[1])
    prompt = '\\textbf{' + str(number) + '.}\n\n'
    if bounds[0] <= number <= bounds[1]:
        prompt += '\\textit{Yêu cầu chung (' + str(bounds[0]) + '–' + str(bounds[1]) + '):} ' + shared + '\n\n'
    prompt += fragment
    context = {
        27: r'Công thức Bài 26: $\bar x=\frac1{2A}\oint_C x^2\,dy$, $\bar y=-\frac1{2A}\oint_C y^2\,dx$, với $C$ định hướng dương và $A$ là diện tích miền.',
        28: r'Công thức Bài 26: $\bar x=\frac1{2A}\oint_C x^2\,dy$, $\bar y=-\frac1{2A}\oint_C y^2\,dx$, với $C$ định hướng dương và $A$ là diện tích miền.',
        30: r'Công thức Bài 29: $I_x=-\frac\rho3\oint_C y^3\,dx$, $I_y=\frac\rho3\oint_C x^3\,dy$, với $C$ định hướng dương.',
        33: r'Trường vectơ trong Ví dụ 5 là $\mathbf F(x,y)=\frac{-y\mathbf i+x\mathbf j}{x^2+y^2}$.',
        34: r'Phương trình 3: $\int_C Q\,dy=\iint_D\frac{\partial Q}{\partial x}\,dA$, với $C$ là biên định hướng dương của miền đơn $D$.',
    }.get(number)
    if context:
        prompt += '\n\n' + context
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,36))
assert len(re.findall(r'\\ex\{', theory)) == 5
entry = {'bookKey':'stewart-9','sectionKey':'16-4','title':'16.4. Định lý Green','contentFormat':'html-latex','content':html(theory)+'<h1>16.4. Bài tập</h1>\n'+html(exercises[:tokens[0].start()]),'sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':13,'exampleCount':5,'lastExercise':35,'note':'Nội dung từ gói TeX §16.4; 13 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-16-4.json',entry),('data/books/exercises/stewart-16-4.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-16-3-a5144838)', 'stewart-16-3-a5144838|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'16-2','16-3'].map", "'16-2','16-3','16-4'].map"))
print(key,len(records),'questions',len(names),'images')
