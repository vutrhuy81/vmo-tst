"""Import the supplied section and matching original image package, offline."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile

root = pathlib.Path(__file__).resolve().parent.parent
source = pathlib.Path(sys.argv[1])
raw = source.read_text()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
key = 'stewart-12-4-supp-' + digest[:8]

manifest_path = root / 'data/books/asset-manifest.json'
manifest = json.loads(manifest_path.read_text())
assets = root / 'data/books/assets' / key
assets.mkdir(parents=True, exist_ok=True)
names = []
package=zipfile.ZipFile(sys.argv[2])
assert package.read("Bo_sung_12_4/"+source.name)==source.read_bytes(), 'TeX/package mismatch'
for path in package.namelist():
    if not re.fullmatch(r'Bo_sung_12_4/assets/[a-z0-9_]+\.png',path): continue
    name=pathlib.PurePosixPath(path).name
    data=package.read(path)
    (assets/name).write_bytes(data)
    names.append(name)
    manifest[key+'/'+name]={'file':key+'/'+name,'mime':'image/png','sha256':hashlib.sha256(data).hexdigest()}
assert len(names)==1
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



catalog_path=root/'data/books/exercises/stewart-12-4.json'
catalog=json.loads(catalog_path.read_text())
records=[r for r in catalog['exercises'] if r['number']<=54]
assert [r['number'] for r in records]==list(range(1,55))
tokens=list(re.finditer(r'\\prj\{(\d+)\}',body))
assert [int(m[1]) for m in tokens]==list(range(1,4))
intro=body[:tokens[0].start()]
for i,m in enumerate(tokens):
    n=int(m[1])
    fragment=body[m.end():tokens[i+1].start() if i+1<len(tokens) else len(body)]
    records.append({'number':54+n,'title':'Dự án khám phá — Bài '+str(n),'content':html(r'\textbf{Dự án khám phá — Hình học của tứ diện — Bài '+str(n)+'}'+'\n\n'+intro+'\n\n'+fragment)})
catalog['exercises']=records
catalog_path.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
entry_path=root/'data/books/imports/stewart-12-4.json'
entry=json.loads(entry_path.read_text())
entry['sourceInfo'].update(assetCount=11,lastExercise=54,projectExerciseCount=3,supplementFilename=source.name,supplementSha256=digest)
entry['sourceInfo']['note']='Nội dung §12.4 và phần bổ sung chính thức kèm gói §12.5; 11 PNG nguyên bản.'
entry_path.write_text(json.dumps(entry,ensure_ascii=False,indent=2)+'\n')
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(root/'data/books/sources'/source.name).write_bytes(source.read_bytes())
target=root/'books.js'
s=target.read_text()
if key not in s:s=s.replace('stewart-12-5-0624d994)', 'stewart-12-5-0624d994|'+key+')')
target.write_text(s)
target=root/'lib/books.js'
s=target.read_text().replace("key==='12-2'?':exercises-v2'", "['12-2','12-4'].includes(key)?':exercises-v2'")
if "if(key==='12-4'){" not in s:
    pos=s.index("  if(key==='7-2'){")
    s=s[:pos]+"""  if(key==='12-4'){
   await db.collection('content_blocks').findOneAndUpdate({_id:stable('stewart-9:12-4'),group,bookType:'section',status:'published',version:2,content:entry.content,'sourceInfo.sha256':entry.sourceInfo.sha256,'sourceInfo.assetCount':10},{$set:{sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}});
  }
"""+s[pos:]
target.write_text(s)
print(key,len(records),'questions',len(names),'supplement images')
