import {ObjectId} from 'mongodb';
import crypto from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {allows} from './education-access.js';
import {repairBookImagePlaceholders} from './book-image-repair.js';
const group='university_books';
const fail=(message,status=400)=>Object.assign(new Error(message),{status});
const id=value=>typeof value==='string'&&/^[a-f0-9]{24}$/i.test(value)?new ObjectId(value):null;
const stable=value=>new ObjectId(crypto.createHash('sha256').update(`books:${value}`).digest('hex').slice(0,24));
const text=(value,max,required=false)=>{if(typeof value!=='string'||value.length>max||required&&!value.trim())throw fail('Nội dung thiếu hoặc vượt độ dài cho phép.');return value.trim();};
function access(session,write=false){if(!allows(session,'university')||write&&session.role!=='admin')throw fail(write?'Chỉ Admin được quản lý Sách học.':'Sách học thuộc cấp Đại học.',403);}
const view=({_id,...doc})=>({...doc,id:String(_id)});
// Only replace the exact earlier §7.2 import; preserve edits and concurrent writes.
const previous72=JSON.parse(await readFile(new URL('../data/books/stewart-7-2-previous.json',import.meta.url),'utf8'));
async function refreshPublishedSection(col,row,expected,content,sourceInfo){
 if(!row||row.status!=='published'||![expected].flat().includes(crypto.createHash('sha256').update(row.content||'').digest('hex')))return;
 await col.findOneAndUpdate({_id:row._id,status:'published',version:row.version,content:row.content},
  {$set:{content,...(sourceInfo?{sourceInfo}:{}),updatedAt:new Date()},$inc:{version:1}});
}
let seedPromise;
const imports=new Map(),exerciseCatalogs=new Map();
const sectionFiles=new Map(['1-1','1-2','1-3','1-4','1-5','1-review','1-principles','2-1','2-2','2-3','2-4','2-5','2-6','2-7','2-8','2-review','2-plus','3-2','3-3','3-4','3-5','3-6','3-7','3-8','3-9','3-10','3-11','3-review','3-plus','4-1','4-2','4-3','4-4','4-5','4-6','4-7','4-8','4-9','4-review','4-plus','5-1','5-2','5-3','5-4','5-5','5-review','5-plus','6-1','6-2','6-3','6-4','6-5','6-review','6-plus','7-1','7-2','7-3','7-4','7-5','7-6','7-7','7-8','7-review','7-plus','8-1','8-2','8-3','8-4','8-5','8-review','8-plus','9-1','9-2','9-3','9-4','9-5','9-6','9-review','9-plus','10-1','10-2','10-3','10-4','10-5','10-6','10-review','10-plus','11-1','11-2','11-3','11-4','11-5','11-6','11-7','11-8','11-9','11-10','11-11','11-review','11-plus','12-1','12-2','12-3','12-4','12-5','12-6','12-review','12-plus','13-1','13-2','13-3','13-4','13-review','13-plus','14-1','14-2','14-3','14-4','14-5','14-6','14-7','14-8','14-review','14-plus','15-1','15-2','15-3','15-4','15-5','15-6','15-7','15-8','15-9','15-review','15-plus','16-1','16-2','16-3','16-4','16-5','16-6','16-7','16-8','16-9','16-10','16-review','16-plus','app-A','app-B','app-C','app-D','app-E','app-F','app-G','app-H','app-H-ch-1','app-H-ch-2','app-H-ch-3','app-H-ch-4','app-H-ch-5','app-H-ch-6','app-H-ch-7','app-H-ch-8','app-H-ch-9','app-H-ch-10','app-H-ch-11','app-H-ch-12','app-H-ch-13','app-H-ch-14','app-H-ch-15','app-H-ch-16'].map(key=>[String(stable(`stewart-9:${key}`)),key]));
async function importSections(db){
 for(const key of sectionFiles.values()){
  if(!imports.has(key))imports.set(key,readFile(new URL(`../data/books/imports/stewart-${key}.json`,import.meta.url),'utf8').then(JSON.parse).catch(e=>{imports.delete(key);throw e;}));
  const entry=await imports.get(key);
  // Fill only untouched published placeholders, preserving all Admin edits and deletions.
  await db.collection('content_blocks').findOneAndUpdate({_id:stable(`stewart-9:${key}`),group,bookType:'section',status:'published',version:1,content:''},
   {$set:{title:entry.title,content:entry.content,contentFormat:entry.contentFormat,sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}},{returnDocument:'after'});
  if(key==='app-H'){
   const col=db.collection('content_blocks');
   await refreshPublishedSection(col,await col.findOne({_id:stable('stewart-9:app-H')}),
    ['1aad092f339616d78a13b5f78b6dbca38910e0418763544d2a76cb20c7132d0a', '7274ef4f97be38073108bd1f2f95cbfa255847e0f4713b97ee4227d10621439f', '9d99ff215248bb23234472e50ade164483fcb76b5cffdc0833b01ff4fc8c2061', '66ca5678ceb2c9c46e1d6dfd03715cb48d6b424ff27708d8291d07a94d8bc367'],entry.content,entry.sourceInfo);
  }
  if(key==='12-2'){
   // Refresh only metadata of the untouched original import when the supplement arrives.
   await db.collection('content_blocks').findOneAndUpdate({_id:stable('stewart-9:12-2'),group,bookType:'section',status:'published',version:2,content:entry.content,'sourceInfo.sha256':entry.sourceInfo.sha256,'sourceInfo.assetCount':32},{$set:{sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}});
  }
  if(key==='12-4'){
   await db.collection('content_blocks').findOneAndUpdate({_id:stable('stewart-9:12-4'),group,bookType:'section',status:'published',version:2,content:entry.content,'sourceInfo.sha256':entry.sourceInfo.sha256,'sourceInfo.assetCount':10},{$set:{sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}});
  }
  if(key==='7-2'){
   const col=db.collection('content_blocks');
   await refreshPublishedSection(col,await col.findOne({_id:stable('stewart-9:7-2')}),previous72.sectionSha256,entry.content,entry.sourceInfo);
  }
  // §6.2: repair original image placeholders, preserving Admin-edited sections.
  if(key==='6-2'){
   await db.collection('content_blocks').findOneAndUpdate({
    _id:stable('stewart-9:6-2'),group,bookType:'section',status:'published',
    version:2,'sourceInfo.assetCount':0,content:{$regex:'chưa có tệp ảnh'}
   },{$set:{content:entry.content,sourceInfo:entry.sourceInfo,updatedAt:new Date()},$inc:{version:1}});
  }
  if(key==='5-1'||key==='5-2'){
   const col=db.collection('content_blocks');
   const row=await col.findOne({_id:stable(`stewart-9:${key}`),group,bookType:'section',status:'published'});
   await repairBookImagePlaceholders(col,row,entry.content);
  }
 }
}
let apCatalog;
const loadAP=()=>apCatalog ||= readFile(new URL('../data/books/ap-calculus-bc.json',import.meta.url),'utf8').then(JSON.parse);
const apCourses=[
 ['Math',['AP Calculus AB','AP Calculus BC','PreCalculus']],
 ['Computer Science',['AP Computer Science A']],
 ['AP Physics',['AP Physics 1: Algebra-Based','AP Physics 2: Algebra-Based','AP Physics C: Mechanics']],
];
async function seedAP(db){
 const col=db.collection('content_blocks');
 const marker=stable('ap-catalog-v3');
 if(await col.findOne({_id:marker}))return;
 const insert=async(key,doc)=>{
  const _id=stable(key);
  try{await col.updateOne({_id},{$setOnInsert:{...doc,group,educationLevel:'ap',status:'published',version:1,createdAt:new Date()}},{upsert:true});}
  catch(error){if(error.code!==11000)throw error;}
  return String(_id);
 };
 for(const [order,[name,courses]] of apCourses.entries()){
  const categoryId=await insert('ap:category:'+name,{bookType:'category',name,order});
  for(const [order,title] of courses.entries()){
   const bookId=await insert('ap:course:'+title,{bookType:'book',categoryId,title,order});
   for(const [examIndex,[exam,entry]] of Object.entries(await loadAP()).entries()){
    if((entry.course||'AP Calculus BC')!==title)continue;
    const key=(title==='AP Calculus AB'?'ap:ab:':'ap:bc:')+exam;
    const section=async(suffix,fields)=>insert(key+suffix,{bookType:'section',bookId,parentId:'',content:'',...fields});
    const examId=await section('',{title:entry.title,order:examIndex});
    for(const [index,label] of ['Section I — Trắc nghiệm','Section II — Tự luận'].entries()){
     const parentId=await section(':'+index,{title:label,order:index,parentId:examId});
     for(const part of [0,1]){
      const apPart=index*2+part;
      await section(':part:'+apPart,{title:entry.parts[apPart].title,originalTitle:entry.title+' · '+label,order:part,parentId,apExam:exam,apPart,content:'<h4>Câu hỏi</h4>',contentFormat:'html-latex'});
     }
    }
   }
  }
 }
 await insert('ap-catalog-v3',{bookType:'seed'});
}
let assetPromise;
export async function readBookAsset(session,key){
 if(typeof key!=='string')throw fail('Hình sách không hợp lệ.',404);
 if(key.startsWith('ap-bc/')){
  if(!allows(session,'ap'))throw fail('Cần quyền truy cập AP.',403);
  if(!/^ap-bc\/(?:sample|2012|2016|oak|dv1)_[1-4]_\d{1,2}(?:_figure)?\.png$/.test(key))throw fail('Không tìm thấy hình.',404);
  try{return{bytes:await readFile(new URL('../data/books/assets/'+key,import.meta.url)),mime:'image/png'};}
  catch(error){if(error.code==='ENOENT')throw fail('Không tìm thấy hình.',404);throw error;}
 }
 access(session);
 assetPromise ||= readFile(new URL('../data/books/asset-manifest.json',import.meta.url),'utf8').then(JSON.parse);
 const manifest=await assetPromise;
 if(!Object.hasOwn(manifest,key))throw fail('Không tìm thấy hình sách.',404);
 return{bytes:await readFile(new URL('../data/books/assets/'+manifest[key].file,import.meta.url)),mime:manifest[key].mime};
}
async function seed(db){
 const col=db.collection('content_blocks');
 const marker=stable('seed-stewart-9-v1');
 const insert=async(key,doc)=>{const _id=stable(key);try{await col.findOneAndUpdate({_id},{$setOnInsert:{...doc,_id,group,educationLevel:'university',status:'published',version:1,createdAt:new Date()}},{upsert:true,returnDocument:'after'});}catch(e){if(e.code!==11000)throw e;}};
 const seedAnswerChapters=async()=>{
  const chapterMarker=stable('seed-stewart-9-app-H-chapters-v1');
  if(await col.findOne({_id:chapterMarker}))return;
  const parentId=stable('stewart-9:app-H');
  if(!await col.findOne({_id:parentId,status:'published'}))return;
  const bookId=String(stable('stewart-9'));
  for(let chapter=1;chapter<=16;chapter++){
   await insert(`stewart-9:app-H-ch-${chapter}`,{
    bookType:'section',bookId,parentId:String(parentId),title:`Chương ${chapter}`,order:chapter,content:'',answerChapter:chapter,
   });
  }
  await insert('seed-stewart-9-app-H-chapters-v1',{bookType:'seed'});
 };
 if(await col.findOne({_id:marker})){await seedAnswerChapters();await importSections(db);return;}
 const defaults=['Giải tích','Đại số tuyến tính','Toán rời rạc','Xác suất thống kê','Toán học khác'];
 for(const [order,name]of defaults.entries())await insert(`category-${order}`,{bookType:'category',name,order});
 seedPromise ||= readFile(new URL('../data/books/stewart-9-toc.json',import.meta.url),'utf8').then(JSON.parse).catch(e=>{seedPromise=null;throw e;});
 const data=await seedPromise,bookId=String(stable('stewart-9'));
 await insert('stewart-9',{bookType:'book',categoryId:String(stable('category-0')),title:data.title,authors:data.authors,edition:data.edition,sourceNote:data.sourceNote});
 for(const row of data.sections)await insert(`stewart-9:${row.key}`,{bookType:'section',bookId,parentId:row.parent?String(stable(`stewart-9:${row.parent}`)):'',title:row.title,originalTitle:row.originalTitle,printedPage:row.page,order:row.order,content:''});
 await insert('seed-stewart-9-v1',{bookType:'seed'});
 await seedAnswerChapters();
 await importSections(db);
}
async function sectionExercises(db,book,section){
 const key=sectionFiles.get(String(section._id));
 const isAP=book.educationLevel==='ap';
 if(section.status!=='published'||!section.content)return [];
 let catalog;
 if(isAP){
  if(!section.apExam)return [];
  catalog=(await loadAP())[section.apExam].parts[section.apPart];
 }else{
  if(!key||key.startsWith('app-H-ch-'))return [];
  if(!exerciseCatalogs.has(key))exerciseCatalogs.set(key,readFile(new URL(`../data/books/exercises/stewart-${key}.json`,import.meta.url),'utf8').then(JSON.parse).catch(e=>{exerciseCatalogs.delete(key);throw e;}));
  catalog=await exerciseCatalogs.get(key);
 }
 if(!catalog.exercises.length)return [];
 const setKey=`books:${book._id}:${section._id}`,setId=stable(setKey),now=new Date();
 const insert=async(col,_id,doc)=>{try{return await db.collection(col).findOneAndUpdate({_id},{$setOnInsert:{...doc,_id}},{upsert:true,returnDocument:'after'});}catch(e){if(e.code!==11000)throw e;return db.collection(col).findOne({_id});}};
 const metadata={educationLevel:isAP?'ap':'university',sourceGroup:group,bookId:String(book._id),bookSectionId:String(section._id),courseName:book.title};
 const set=await insert('content_sets',setId,{...metadata,key:setKey,group,contentType:'book_exercises',title:`${book.title} · ${section.title}`,status:'published',createdAt:now});
 if(set.status!=='published')return [];
 // Stable keys and insert-only initialization preserve source edits, guides and submissions.
 const marker=stable(setKey+(['12-2','12-4'].includes(key)?':exercises-v2':':exercises-v1'));
 if(!await db.collection('content_blocks').findOne({_id:marker})){
  for(let i=0;i<catalog.exercises.length;i+=8)await Promise.all(catalog.exercises.slice(i,i+8).map(entry=>{
   const contentKey=`${setKey}:exercise-${entry.number}`;
   return insert('problems',stable(contentKey),{...metadata,contentKey,setKey,setId,setTitle:set.title,sourceType:'book_exercise',contentType:'book_exercises',
    questionNumber:entry.number,order:entry.number,title:entry.title||`Bài tập ${entry.number}`,shortLabel:entry.title||`Bài tập ${entry.number}`,topic:isAP?`${section.apPart<2?'Section I':'Section II'} · ${section.title}`:section.title,content:entry.content,contentFormat:'html-latex',
    referenceSolution:'',referenceSolutionVerified:false,referenceLinks:[],version:1,maxScore:5,status:'published',allowSubmission:true,allowAiEvaluation:true,createdAt:now,updatedAt:now});
  }));
  await insert('content_blocks',marker,{group,educationLevel:metadata.educationLevel,bookType:'exercise_seed',status:'published'});
 }
 if(key==='7-2'){
  const col=db.collection('problems');
  for(const entry of catalog.exercises){
   const row=await col.findOne({_id:stable(`${setKey}:exercise-${entry.number}`)});
   await refreshPublishedSection(col,row,previous72.exercises[entry.number],entry.content);
  }
 }
 // §6.2: repair only unedited imported exercise placeholders.
 if(key==='6-2'){
  for(const entry of catalog.exercises){
   const contentKey=`${setKey}:exercise-${entry.number}`;
   await db.collection('problems').findOneAndUpdate({
    _id:stable(contentKey),setKey,status:'published',version:1,content:{$regex:'chưa có tệp ảnh'}
   },{$set:{content:entry.content,updatedAt:new Date()}});
  }
 }
 const rows=await db.collection('problems').find({setKey,status:'published'}).sort({questionNumber:1}).limit(1000).toArray();
 if(isAP){
  const col=db.collection('problems');
  const canonical=new Map(catalog.exercises.map(entry=>[entry.number,entry]));
  await Promise.all(rows.map(async (row,index)=>{
   const entry=canonical.get(row.questionNumber);
   if(!entry?.previousImageContent||row.content!==entry.previousImageContent)return;
   const updated=await col.findOneAndUpdate({
    _id:row._id,status:'published',content:entry.previousImageContent
   },{$set:{content:entry.content,updatedAt:now},$inc:{version:1}},{returnDocument:'after'});
   rows[index]=updated||await col.findOne({_id:row._id});
  }));
 }
 if(key==='5-1'||key==='5-2'){
  const canonical=new Map(catalog.exercises.map(entry=>[entry.number,entry.content]));
  for(let i=0;i<rows.length;i++)if(canonical.has(rows[i].questionNumber))rows[i]=await repairBookImagePlaceholders(db.collection('problems'),rows[i],canonical.get(rows[i].questionNumber));
 }
 return rows.filter(row=>row?.status==='published').map(view);
}
// Only server-resolved book assets can enter model requests, never arbitrary URLs from the client.
export async function readBookProblemImages(reference,session){
 const images=[];
 for(const key of [...new Set(reference.bookAssetKeys||[])].slice(0,8)){
  const asset=await readBookAsset(session,key);images.push(`data:${asset.mime};base64,${asset.bytes.toString('base64')}`);
 }return images;
}
async function get(col,kind,value,deleted=false){const _id=id(value);if(!_id)throw fail('Mã dữ liệu không hợp lệ.');const row=await col.findOne({_id,group,bookType:kind,...(deleted?{}:{status:'published'})});if(!row)throw fail('Không tìm thấy dữ liệu.',404);return row;}
const apExamTitles={
 '2012':'Đề luyện tập 2012',
 '2016':'Đề luyện tập quốc tế 2016',
 sample:'Đề mẫu 01',
 bc2:'Đề mẫu 02',
 pr2:'Princeton Review · Đề 01',
 dv1:'DV Practice · Đề 01',
 oak:'Oak Hall · Đề 01 (2024–2025)'
};
export async function readBooks(db,session,query={}){
 const isAP=query.level==='ap';
 if(isAP){if(!allows(session,'ap'))throw fail('Cần quyền truy cập AP.',403);await seedAP(db);}else{access(session);await seed(db);}
 const col=db.collection('content_blocks');
 if(!query.bookId){const rows=await col.find({group,educationLevel:isAP?'ap':{$ne:'ap'},bookType:{$in:['category','book']},status:'published'},{projection:{content:0}}).sort({order:1,createdAt:1,_id:1}).limit(1500).toArray();return{categories:rows.filter(r=>r.bookType==='category').map(view),books:rows.filter(r=>r.bookType==='book').map(view)};}
 const book=await get(col,'book',query.bookId);
 if((book.educationLevel==='ap')!==isAP)throw fail('Không tìm thấy dữ liệu.',404);
 if(query.sectionId){const section=await get(col,'section',query.sectionId,session.role==='admin'&&query.includeDeleted==='1');if(section.bookId!==String(book._id))throw fail('Mục không thuộc sách.',404);return{book:view(book),section:view(section),exercises:await sectionExercises(db,book,section),exerciseHeading:isAP?'Câu hỏi':sectionFiles.has(String(section._id))?(['2-plus','3-plus','4-plus','5-plus','6-plus','7-plus','8-plus','9-plus','10-plus','11-plus','12-plus','13-plus','14-plus','15-plus','16-plus'].includes(sectionFiles.get(String(section._id)))?'Bài toán':['1-review','1-principles','2-review','3-review','4-review','5-review','6-review','7-review','8-review','9-review','10-review','11-review','12-review','13-review','14-review','15-review','16-review','app-A','app-B','app-C','app-D','app-E','app-G'].includes(sectionFiles.get(String(section._id)))?'Bài tập':sectionFiles.get(String(section._id)).replace('-','.')+'. Bài tập'):''};}
 const rows=await col.find({group,bookType:'section',bookId:String(book._id),...(session.role==='admin'&&query.includeDeleted==='1'?{}:{status:'published'})},{projection:{content:0}}).sort({order:1,_id:1}).limit(1000).toArray();const sections=rows.map(view);
 if(isAP){
  const titles=new Map(Object.entries(await loadAP()).map(([key,entry])=>[
   String(stable((entry.course==='AP Calculus AB'?'ap:ab:':'ap:bc:')+key)),
   apExamTitles[key]||entry.title
  ]));
  for(const section of sections)if(titles.has(section.id))section.apNavTitle=titles.get(section.id);
 }
 return{book:view(book),sections};
}
export async function mutateBooks(db,session,action,payload={}){
 access(session,true);await seed(db);const col=db.collection('content_blocks');
 const saveKind={'books_save_category':'category','books_save_book':'book','books_save_section':'section'}[action];
 if(saveKind){
  const existing=payload.id?await get(col,saveKind,payload.id):null;
  let fields;
  if(saveKind==='category'){const name=text(payload.name,160,true);const rows=await col.find({group,bookType:'category',status:'published'}).limit(201).toArray();if(!existing&&rows.length>=200)throw fail('Tối đa 200 nhóm sách.');if(rows.some(r=>String(r._id)!==payload.id&&r.name.toLocaleLowerCase('vi')===name.toLocaleLowerCase('vi')))throw fail('Tên nhóm đã tồn tại.',409);fields={name};}
  if(saveKind==='book'){if(!existing&&(await col.find({group,bookType:'book'}).limit(1001).toArray()).length>=1000)throw fail('Tối đa 1000 sách.');const category=await get(col,'category',payload.categoryId);fields={categoryId:String(category._id),title:text(payload.title,300,true),authors:text(payload.authors||'',300),edition:text(payload.edition||'',120)};}
  if(saveKind==='section'){
   const book=await get(col,'book',existing?.bookId||payload.bookId);const bookId=String(book._id);
   const rows=await col.find({group,bookType:'section',bookId}).limit(1001).toArray();if(!existing&&rows.length>=1000)throw fail('Tối đa 1000 mục trong một sách.');
   const parentId=existing?existing.parentId:(payload.parentId||'');
   if(parentId){let parent=await get(col,'section',parentId);if(parent.bookId!==bookId)throw fail('Mục cha không thuộc sách.');let depth=1;while(parent.parentId){if(++depth>=6)throw fail('Mục lục tối đa 6 cấp.');parent=await get(col,'section',parent.parentId);} }
   const order=Number(payload.order??existing?.order??rows.length+1);if(!Number.isInteger(order)||order<0||order>100000)throw fail('Thứ tự không hợp lệ.');
   const contentFormat=payload.contentFormat??existing?.contentFormat??'plain-latex';
   if(!['plain-latex','html-latex'].includes(contentFormat))throw fail('Định dạng nội dung không hợp lệ.');
   fields={bookId,parentId,title:text(payload.title,300,true),content:text(payload.content||'',100000),contentFormat,order};
  }
  if(existing){if(!Number.isInteger(payload.expectedVersion)||payload.expectedVersion!==existing.version)throw fail('Dữ liệu đã thay đổi. Hãy tải lại trước khi lưu.',409);
   const saved=await col.findOneAndUpdate({_id:existing._id,group,status:'published',version:payload.expectedVersion},{$set:{...fields,updatedAt:new Date(),updatedBy:session.username},$inc:{version:1}},{returnDocument:'after'});if(!saved)throw fail('Dữ liệu đã thay đổi. Hãy tải lại.',409);return view(saved);}
  const _id=new ObjectId(),doc={...fields,_id,group,educationLevel:'university',bookType:saveKind,status:'published',version:1,createdAt:new Date(),createdBy:session.username};await col.insertOne(doc);return view(doc);
 }
 if(['books_delete_section','books_restore_section'].includes(action)){
  const row=await get(col,'section',payload.id,true);if(!Number.isInteger(payload.expectedVersion)||row.version!==payload.expectedVersion)throw fail('Dữ liệu đã thay đổi. Hãy tải lại.',409);
  const restore=action==='books_restore_section';if(restore&&row.parentId)await get(col,'section',row.parentId);
  const rows=await col.find({group,bookType:'section',bookId:row.bookId}).limit(1000).toArray();
  const affected=new Set([String(row._id)]);let added=true;while(added){added=false;for(const item of rows)if(affected.has(item.parentId)&&!affected.has(String(item._id))){affected.add(String(item._id));added=true;}}
  // Soft-delete/restore a subtree, retaining content and identity for recovery.
  const update={$set:{status:restore?'published':'deleted',updatedBy:session.username,updatedAt:new Date()},$inc:{version:1}};
  const changed=await col.findOneAndUpdate({_id:row._id,group,version:payload.expectedVersion},update,{returnDocument:'after'});if(!changed)throw fail('Dữ liệu đã thay đổi. Hãy tải lại.',409);
  await col.updateMany({group,bookType:'section',_id:{$in:[...affected].filter(value=>value!==String(row._id)).map(value=>new ObjectId(value))}},update);
  await db.collection('content_sets').updateMany({group,bookSectionId:{$in:[...affected]}},{$set:{status:restore?'published':'deleted'}});
  await db.collection('problems').updateMany({sourceGroup:group,bookSectionId:{$in:[...affected]}},{$set:{status:restore?'published':'deleted'}});
  return{id:payload.id,affected:affected.size};
 }
 throw fail('Thao tác Sách học không hợp lệ.');
}







