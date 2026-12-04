"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-12-2-supp-' + digest[:8]

manifest_path = root / 'data/books/asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
assets = root / 'data/books/assets' / key
assets.mkdir(parents=True, exist_ok=True)
names = []
package=zipfile.ZipFile(sys.argv[2])
assert package.read("Bo_sung_12_2/"+source.name)==source.read_bytes(), 'TeX/package mismatch'
for path in package.namelist():
    if not re.fullmatch(r'Bo_sung_12_2/assets/[a-z0-9_]+\.png',path): continue
    name=pathlib.PurePosixPath(path).name
    data=package.read(path)
    (assets/name).write_bytes(data)
    names.append(name)
    manifest[key+'/'+name]={'file':key+'/'+name,'mime':'image/png','sha256':hashlib.sha256(data).hexdigest()}
assert len(names)==2
body = raw.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
# Remove print-only page controls before splitting independently usable problems.
body = body.replace(r'{\LARGE\bfseries §12.3 — Tích vô hướng}', r'\textbf{§12.3 — Tích vô hướng}')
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


exercises,project=body.split(r'\section*{Dự án khám phá — Hình dạng của dây xích treo}',1)
catalog_path=root/'data/books/exercises/stewart-12-2.json'
catalog=json.loads(catalog_path.read_text())
records=[r for r in catalog['exercises'] if r['number']<=48]
assert [r['number'] for r in records]==list(range(1,49))
tokens=list(re.finditer(r'\\bt\{(\d+)\}',exercises))
assert [int(m[1]) for m in tokens]==list(range(49,53))
for i,m in enumerate(tokens):
    n=int(m[1])
    fragment=exercises[m.end():tokens[i+1].start() if i+1<len(tokens) else len(exercises)]
    prompt=r'\textbf{'+str(n)+'.} '+fragment
    if n==49:
        prompt+=r'\par\textit{Tính chất 2 (tính kết hợp):} $(\mathbf a+\mathbf b)+\mathbf c=\mathbf a+(\mathbf b+\mathbf c)$.'
    if n==50:
        prompt+=r'\par\textit{Tính chất 5:} $c(\mathbf a+\mathbf b)=c\mathbf a+c\mathbf b$.'
    records.append({'number':n,'content':html(prompt)})
tokens=list(re.finditer(r'\\prj\{(\d+)\}',project))
assert [int(m[1]) for m in tokens]==list(range(1,5))
intro=project[:tokens[0].start()]
for i,m in enumerate(tokens):
    n=int(m[1])
    fragment=project[m.end():tokens[i+1].start() if i+1<len(tokens) else len(project)]
    records.append({'number':52+n,'title':'Dự án khám phá — Bài '+str(n),'content':html(r'\textbf{Dự án khám phá — Hình dạng của dây xích treo — Bài '+str(n)+'}'+'\n\n'+intro+'\n\n'+fragment)})
catalog['exercises']=records
catalog_path.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
entry_path=root/'data/books/imports/stewart-12-2.json'
entry=json.loads(entry_path.read_text())
entry['sourceInfo'].update(assetCount=34,lastExercise=52,projectExerciseCount=4,supplementFilename=source.name,supplementSha256=digest)
entry['sourceInfo']['note']='Nội dung §12.2 và phần bổ sung chính thức kèm gói §12.3; 34 PNG nguyên bản.'
entry_path.write_text(json.dumps(entry,ensure_ascii=False,indent=2)+'\n')
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-12-3-2e2745ff)', 'stewart-12-3-2e2745ff|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
s=target.read_text()
# A new marker triggers insert-only seeding of the additional exercises; existing records are never overwritten.
s=s.replace("stable(setKey+':exercises-v1')","stable(setKey+(key==='12-2'?':exercises-v2':':exercises-v1'))")
if "Refresh only metadata of the untouched original import" not in s:
    pos=s.index("  if(key==='7-2'){")
    s=s[:pos]+"""  if(key==='12-2'){
   // Refresh only metadata of the untouched original import when the supplement arrives.
   await db.collection('content_blocks').findOneAndUpdate({_id:stable('stewart-9:12-2'),group,bookType:'section',status:'published',version:2,content:entry.content,'sourceInfo.sha256':entry.sourceInfo.sha256,'sourceInfo.assetCount':32},{$set:{sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}});
  }
"""+s[pos:]
target.write_text(s)
print(key,len(records),'questions',len(names),'supplement images')
