"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-14-3-' + digest[:8]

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
assert len(names)==10
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\LARGE\bfseries §14.3 — Đạo hàm riêng}', r'\textbf{§14.3 — Đạo hàm riêng}')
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
    # Convert print-only table coloring; preserve all values.
    tex=tex.replace(r'>{\columncolor{green!12}}','').replace(r'\rowcolor{green!12}','')
    tex = re.sub(r'\\ex\{(\d+)\}', r'\n\n\\textbf{Ví dụ \1.} ', tex)
    tex = tex.replace('\\sol', r'\textit{Lời giải.} ')
    tex = re.sub(r'\\group\{([^}]+)\}', r'\n\n\\textbf{\1}\n\n', tex)
    result = subprocess.run(['pandoc', '-f', 'latex', '-t', 'html', '--mathjax', '--wrap=none'], input=tex, text=True, capture_output=True, check=True)
    assert not result.stderr, result.stderr
    output = result.stdout
    if 'Bảng 1. Chỉ số nhiệt' in tex:
        # Preserve the source table's highlighted row/column via semantic bold.
        def emphasize(table):
            def row(m):
                idx=[-1]
                def cell(c):
                    idx[0]+=1
                    return c[1]+'<strong>'+c[2]+'</strong>'+c[3] if idx[0]==5 or '">96</td>' in m[0].splitlines()[1] else c[0]
                return re.sub(r'(<t[dh][^>]*>)(.*?)(</t[dh]>)',cell,m[0])
            return re.sub(r'<tr[^>]*>.*?</tr>',row,table[0],flags=re.S)
        output=re.sub(r'<table>.*?</table>',emphasize,output,count=1,flags=re.S)
    for name in names:
        output = output.replace('src="' + key + '/' + name + '"', 'src="/api/data?resource=book_asset&amp;asset=' + key + '/' + name + '"')
    return output

theory, exercises = body.split('\\section*{14.3 — Bài tập}', 1)
project_title='Dự án khám phá — Suy ra hàm sản xuất Cobb–Douglas'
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
    if number==1:
        table=re.search(r'\\textbf\{Bảng 1\.[^}]+\}.*?\\end\{tabular\}',theory,re.S)
        assert table
        prompt+='\n\n'+table.group(0)
    if number==72:
        image=re.search(r'\\begin\{center\}\\includegraphics\{[^}]+/ex04_05\.png\}.*?\\end\{center\}',exercises,re.S)
        assert image
        prompt+='\n\n'+image.group(0)
    if number in (65,66):
        definition=re.search(r'\\textbf\{4\. Định nghĩa\.\}.*?\\\[f_y\(x,y\).*?\\\]',theory,re.S)
        assert definition
        prompt+='\n\n'+definition.group(0)
    content=html(prompt)
    records.append({'number': number, 'content': content})
assert [r['number'] for r in records] == list(range(1,102))
assert len(re.findall(r'\\ex\{', theory)) == 10
project_tokens=list(re.finditer(r'\\textbf\{(\d+)\.\}',project))
assert [int(m[1]) for m in project_tokens]==[1,2,3,4,5]
intro=project[:project_tokens[0].start()]
for i,m in enumerate(project_tokens):
    n=int(m[1])
    fragment=project[m.end():project_tokens[i+1].start() if i+1<len(project_tokens) else len(project)].strip()
    title='Dự án khám phá — Câu '+str(n)
    prompt=r'\textbf{'+project_title+' — Câu '+str(n)+'}'+'\n\n'+intro+'\n\n'+fragment
    records.append({'number':101+n,'title':title,'content':html(prompt)})
entry = {'bookKey':'stewart-9','sectionKey':'14-3','title':'14.3. Đạo hàm riêng','contentFormat':'html-latex','content':html(theory)+'<h1>14.3. Bài tập</h1>\n'+html(exercises[:tokens[0].start()]),'sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':10,'exampleCount':10,'lastExercise':101,'projectExerciseCount':5,'note':'Nội dung từ gói TeX §14.3; 10 ảnh PNG nguyên bản từ gói TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-14-3.json',entry),('data/books/exercises/stewart-14-3.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-14-2-c4c008b3)', 'stewart-14-2-c4c008b3|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
target.write_text(target.read_text().replace("'14-1','14-2'].map", "'14-1','14-2','14-3'].map"))
print(key,len(records),'questions',len(names),'images')
