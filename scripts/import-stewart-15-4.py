"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-15-4-' + digest[:8]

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
assert len(names)==11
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

theory, exercises = body.split('\\section*{15.4 — Bài tập}', 1)
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)\.', exercises))
references = {14: 13, 16: 15, 19: 5, 20: 8, 21: 17}
fragments = {
    int(token[1]): exercises[token.end():tokens[index + 1].start() if index + 1 < len(tokens) else len(exercises)].strip()
    for index, token in enumerate(tokens) if token[1]
}
records, shared, bounds = [], '', (0, 0)
for index, token in enumerate(tokens):
    end=tokens[index+1].start() if index+1<len(tokens) else len(exercises)
    fragment=exercises[token.end():end].strip()
    if token[2]:
        depth,pos=1,token.end()
        while depth:
            depth+=(exercises[pos]=='{')-(exercises[pos]=='}')
            pos+=1
        shared=exercises[token.end():pos-1]+exercises[pos:end]
        bounds=(int(token[2]),int(token[3]))
        continue
    number = int(token[1])
    prompt = '\\textbf{' + str(number) + '.}\n\n'
    if bounds[0] <= number <= bounds[1]:
        prompt += '\\textit{Yêu cầu chung (' + str(bounds[0]) + '–' + str(bounds[1]) + '):} ' + shared + '\n\n'
    prompt += fragment
    if number in references:
        reference = references[number]
        if reference == 17:
            context = r'Tấm là tam giác vuông cân có hai cạnh góc vuông dài $a$. Mật độ tỉ lệ thuận với bình phương khoảng cách đến đỉnh góc vuông.'
        elif reference == 13:
            context = r'Tấm chiếm phần của hình tròn $x^2+y^2\le1$ trong góc phần tư thứ nhất.'
        elif reference == 15:
            context = r'Biên của tấm gồm hai nửa đường tròn $y=\sqrt{1-x^2}$, $y=\sqrt{4-x^2}$ và các đoạn của trục $x$ nối chúng.'
        else:
            context = fragments[reference]
        prompt += '\n\n' + r'\textit{Dữ kiện Bài ' + str(reference) + ':} ' + context
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,36))
assert len(re.findall(r'\\ex\{', theory)) == 8
entry = {'bookKey':'stewart-9','sectionKey':'15-4','title':'15.4. Ứng dụng của tích phân kép','contentFormat':'html-latex','content':html(theory)+'<h1>15.4. Bài tập</h1>\n'+html(exercises[:tokens[0].start()]),'sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':11,'exampleCount':8,'lastExercise':35,'note':'Nội dung từ gói TeX §15.4; 11 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-15-4.json',entry),('data/books/exercises/stewart-15-4.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-15-3-9a9c1e19)', 'stewart-15-3-9a9c1e19|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'15-1','15-2','15-3'].map", "'15-1','15-2','15-3','15-4'].map"))
print(key,len(records),'questions',len(names),'images')
