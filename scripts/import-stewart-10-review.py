"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-10-review-' + digest[:8]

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
assert len(names)==3
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\Large\bfseries Ôn tập Chương 10}', r'\textbf{Ôn tập Chương 10}')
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


intro, concepts = body.split(r'\section*{Kiểm tra khái niệm}',1)
concepts, truefalse = concepts.split(r'\section*{Câu hỏi đúng–sai}',1)
truefalse, exercises = truefalse.split(r'\section*{Bài tập}',1)
records=[]
def simple_questions(tex, macro, title, count):
    tokens=list(re.finditer(r'\\'+macro+r'\{(\d+)\}',tex))
    assert [int(t[1]) for t in tokens]==list(range(1,count+1))
    shared=tex[:tokens[0].start()]
    for i,t in enumerate(tokens):
        prompt=r'\textbf{'+title+' '+t[1]+'.} '+shared+tex[t.end():tokens[i+1].start() if i+1<len(tokens) else len(tex)]
        records.append({'number':len(records)+1,'title':title+' '+t[1],'content':html(prompt)})
simple_questions(concepts,'kn','Kiểm tra khái niệm — Câu',9)
simple_questions(truefalse,'ds','Đúng–sai — Câu',11)
tokens=list(re.finditer(r'\\bt\{(\d+)\}|\\group\{(\d+)[–−-](\d+)(?:\.[^}]*| — [^}]*)?\}',exercises))
shared,bounds='',(0,0)
for i,t in enumerate(tokens):
    fragment=exercises[t.end():tokens[i+1].start() if i+1<len(tokens) else len(exercises)].strip()
    if t[2]:
        shared,bounds=fragment,(int(t[2]),int(t[3]))
        continue
    n=int(t[1])
    prompt=r'\textbf{Bài tập '+str(n)+'.} '
    if bounds[0]<=n<=bounds[1]:
        prompt+=r'\textit{Yêu cầu chung ('+str(bounds[0])+'–'+str(bounds[1])+'):} '+shared+'\n\n'
    if n in [21,29,47,48,60]:
        prompt+=r'\textit{Dùng công cụ vẽ đồ thị.} '+'\n\n'
    prompt+=fragment
    if n==30:
        prompt+=r'\par\textit{Dữ kiện Bài 29.} $x=t^3-3t$, $y=t^2+t+1$.'
    if n==32:
        prompt+=r'\par\textit{Dữ kiện Bài 31.} $x=2a\cos t-a\cos2t$, $y=2a\sin t-a\sin2t$.'

    records.append({'number':20+n,'title':'Bài tập '+str(n),'content':html(prompt)})
assert [r['number'] for r in records]==list(range(1,83))
entry={'bookKey':'stewart-9','sectionKey':'10-review','title':'Ôn tập','contentFormat':'html-latex','content':html(intro)+html(r'\par Ôn tập gồm 9 câu kiểm tra khái niệm, 11 câu đúng–sai và 62 bài tập. Mỗi câu được trình bày riêng bên dưới.')+'<h1>Bài tập</h1>\n','sourceInfo':{'filename':source.name,'sha256':digest,'assetCount':3,'conceptCheckCount':9,'trueFalseCount':11,'lastExercise':62,'interactiveQuestionCount':82,'note':'Toàn bộ nội dung TeX; 3 ảnh PNG nguyên bản từ gói có TeX khớp từng byte.'}}
for path,value in [('data/books/imports/stewart-10-review.json',entry),('data/books/exercises/stewart-10-review.json',{'exercises':records}),('data/books/asset-manifest.json',manifest)]:
    (root/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-10-6-f37d8de7)', 'stewart-10-6-f37d8de7|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
s=target.read_text().replace("'10-6'].map", "'10-6','10-review'].map")
s=s.replace("'8-review','9-review'].includes", "'8-review','9-review','10-review'].includes")
target.write_text(s)
print(key,len(records),'interactive questions',len(names),'images')
