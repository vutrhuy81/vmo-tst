"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-14-7-' + digest[:8]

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
assert len(names)==17
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\LARGE\bfseries §14.7 — Giá trị lớn nhất và nhỏ nhất}', r'\textbf{§14.7 — Giá trị lớn nhất và nhỏ nhất}')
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

theory, exercises = body.split('\\section*{14.7 — Bài tập}', 1)
project_title='Dự án khám phá — Xấp xỉ bậc hai và điểm tới hạn'
exercises,project=exercises.split(r'\section*{'+project_title+'}',1)
contexts={}
for m in re.finditer(r'\\bt\{(\d+)(?: \[[^\]]+\])?\}',exercises):
    end=re.search(r'\\(?:bt|group)\{',exercises[m.end():])
    contexts[int(m[1])]=exercises[m.end():m.end()+end.start() if end else len(exercises)].strip()
tokens = list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)\.', exercises))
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
    if number in (23,24):
        eq=re.search(r'\\\[D=D\(a,b\).*?\\\]',theory,re.S)
        assert eq
        prompt+='\n\n'+r'\textit{Công thức tham chiếu:} '+eq.group(0)
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,63))
assert len(re.findall(r'\\ex\{', theory)) == 7
project_tokens=list(re.finditer(r'\\prj\{(\d+)\}',project))
assert [int(m[1]) for m in project_tokens]==[1,2,3,4,5]
intro=project[:project_tokens[0].start()]
for i,m in enumerate(project_tokens):
    n=int(m[1])
    fragment=project[m.end():project_tokens[i+1].start() if i+1<len(project_tokens) else len(project)].strip()
    title='Dự án khám phá — Câu '+str(n)
    prompt=r'\textbf{'+project_title+' — Câu '+str(n)+'}'+'\n\n'+intro+'\n\n'+fragment
    if n in (2,3,5):
        prior=project[project_tokens[0].end():project_tokens[1].start()]
        prompt+='\n\n'+r'\textit{Công thức tham chiếu từ Câu 1:} '+re.search(r'\\\[.*?\\\]',prior,re.S).group(0)
    if n==5:
        prior=project[project_tokens[3].end():project_tokens[4].start()]
        prompt+='\n\n'+r'\textit{Dữ kiện tham chiếu từ Câu 4:} '+prior
    records.append({'number':62+n,'title':title,'content':html(prompt)})
entry = {'bookKey':'stewart-9','sectionKey':'14-7','title':'14.7. Giá trị lớn nhất và nhỏ nhất','contentFormat':'html-latex','content':html(theory)+'<h1>14.7. Bài tập</h1>\n'+html(exercises[:tokens[0].start()]),'sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':17,'exampleCount':7,'lastExercise':62,'projectExerciseCount':5,'note':'Nội dung từ gói TeX §14.7; 17 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-14-7.json',entry),('data/books/exercises/stewart-14-7.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-14-6-41600c2c)', 'stewart-14-6-41600c2c|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'14-5','14-6'].map", "'14-5','14-6','14-7'].map"))
print(key,len(records),'questions',len(names),'images')
