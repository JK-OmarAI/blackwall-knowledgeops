'use strict';
const el=id=>document.getElementById(id);
function node(tag,text,cls=''){
 const n=document.createElement(tag); n.textContent=text; if(/[ء-ي]/.test(text)) n.dir=/\.(txt|pdf|docx)\b/i.test(text)&&tag!=='blockquote'?'ltr':'auto'; n.className=cls;return n
}
let key='',busy=false,timer;
function note(message){
 clearTimeout(timer);el('toast').hidden=false;el('toast').textContent=message;
 timer=setTimeout(()=>el('toast').hidden=true,4200)
}
function dialog(title){
 el('mt').textContent=title;el('body').replaceChildren();
 if(!el('modal').open)el('modal').showModal();
 return el('body')
}
async function run(fn){
 if(busy)return;
 busy=true;
 try{await fn()}catch(e){if(el('modal').open)el('modal').close();note(e.message)}finally{busy=false}
}
async function api(path,body,binary=false){
 const r=await fetch('/api/'+path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(body),redirect:'error'});
 if(!r.ok)throw Error((await r.json().catch(()=>({}))).detail||'Service unavailable');
 return binary?r.blob():r.json()
}
async function encoded(file){
 if(file.size>3145728)throw Error('Each file must be under 3 MiB');
 const bytes=new Uint8Array(await file.arrayBuffer());let data='';
 for(let i=0;i<bytes.length;i+=16384)data+=String.fromCharCode(...bytes.subarray(i,i+16384));
 return {name:file.name,content:btoa(data)}
}
el('login').onsubmit=e=>{e.preventDefault();run(async()=>{
 key=el('key').value;el('key').value='';
 await load();el('login').hidden=true;el('desk').hidden=el('lock').hidden=false;
})};
el('lock').onclick=()=>location.reload();
el('close').onclick=()=>el('modal').close();
el('upload').onclick=()=>{if(!busy)el('file').click()};
el('file').onchange=()=>run(async()=>{
 const files=Array.from(el('file').files);el('file').value='';if(!files.length)return;
 const label=el('upload').textContent;
 el('upload').disabled=true;el('upload').textContent='Processing…';
 try{await submit(files)}finally{el('upload').disabled=false;el('upload').textContent=label}
});

let docs=[];
const active=()=>docs.filter(d=>d.active);
const button=(label,fn,cls='plain')=>{const b=node('button',label,cls);b.onclick=()=>run(fn);return b};
function reset(){
 el('feed').replaceChildren();el('rank').replaceChildren();el('examples').replaceChildren();
 const empty=node('div','','empty');
 empty.append(node('h2',active().length?'Find a passage':'Add your first source'),node('p',active().length?'Ask a specific question. Open a citation to compare it with the indexed page.':'Start with a file from the examples folder. Each file is indexed on this machine.'));
 el('feed').append(empty);
 el('rank').append(node('p','Ranked passages will appear here after your first search.','pad'));
 const prompts={'service-handbook.pdf':'What is the first response deadline for priority incidents?','returns-policy.docx':'When are refunds processed?','support-hours.txt':'When does the support desk open?'};
 for(const d of active())if(prompts[d.name])el('examples').append(button(prompts[d.name],()=>ask(prompts[d.name]),''));
}
async function load(){
 docs=await api('sources');el('count').textContent=active().length+' active';
 el('sources').replaceChildren();
 for(const name of new Set(docs.map(d=>d.name))){
  const versions=docs.filter(d=>d.name===name), current=versions.find(d=>d.active);
  const card=node('div','','source'),row=node('div','','split');
  row.append(node('span',name.split('.').pop().toUpperCase(),'tag'),node('span',current?'Indexed · v'+current.version:'Archived',current?'ok':'warn'));
  card.append(row,node('b',name),node('p',current?current.pages+' pages · '+current.count+' passages':'Excluded from retrieval'));
  card.append(button('Manage versions ↗',()=>manage(name,versions,current)));
  el('sources').append(card)
 }
 reset()
}
async function submit(files){
 const file=files[0],expected=docs.find(d=>d.name===file.name.toLowerCase())?.version||0;
 let result;
 try { result=await api('sources',{...await encoded(file),expected}) }
 catch(error){
   if(!error.message.includes('manual review')) throw error;
   const box=dialog('Review the PDF');
   box.append(node('h3',file.name),node('p',error.message,'warn'),
     node('p','Compare the affected pages with the original. Upload a clearer revision under the same name.'));
   el('close').focus();
   return;
 }
 await load();note(result.replayed?'Already indexed as '+result.name:'Indexed '+result.name+' · v'+result.version)
}
function manage(name,versions,current){
 const box=dialog('Source history');box.append(node('h3',name));
 for(const row of versions){
  const line=node('div','','event');
  line.append(node('p','Version '+row.version+' · '+row.pages+' pages · '+row.created+' UTC'),node('p','SHA-256 · '+row.hash,'mono'));
  line.append(button(row.active?'Archive':'Activate version '+row.version,async()=>{
   await api('select',{name,expected:current?.version||0,version:row.active?0:row.version});
   el('modal').close();await load()
  },''));
  box.append(line)
 }
}
function label(h){return h.source+' · p. '+h.page+' · v'+h.version+(h.ocr?' · OCR · verify original':'')}
async function evidence(h){
 const lines=await api('page?'+new URLSearchParams({name:h.source,version:h.version,page:h.page}));
 const box=dialog('Indexed page');
 box.append(node('p',label(h),'mono'));
 for(const row of lines){
  const p=node('p','');p.dir='auto';p.append(node(row.position===h.section?'mark':'span',row.text));box.append(p)
 }
}
async function ask(question){
 el('send').disabled=true;
 try{
  const result=await api('ask',{question});
  if(el('feed').querySelector('.empty'))el('feed').replaceChildren();
  el('examples').replaceChildren();el('rank').replaceChildren();
  el('question').value='';
  const answer=node('div','','answer');
  answer.append(node('small',result.answer?'SOURCE PASSAGE':'NO ANSWER'));
  answer.append(node('blockquote',result.answer||'I could not find enough evidence to answer.'));
  if(result.answer)answer.append(button(label(result.citation)+' ↗',()=>evidence(result.citation),''));
  else answer.append(node('p',result.reason));
  el('feed').append(node('div',question,'question'),answer);
  el('feed').scrollTop=el('feed').scrollHeight;
  result.hits.forEach((h,i)=>{
    const card=node('div','','finding');
    card.append(node('span','0'+(i+1),'tag'),node('span','Score '+h.score.toFixed(2),'mono'),node('b',h.source),node('p',h.text),button('Page '+h.page+' · v'+h.version+' ↗',()=>evidence(h)));
    el('rank').append(card)
  });
  if(!result.hits.length)el('rank').append(node('p','No passages returned.','pad'))
 }finally{el('send').disabled=false}
}
el('ask').onsubmit=e=>{e.preventDefault();run(()=>ask(el('question').value.trim()))};
el('clear').onclick=reset;
el('reload').onclick=()=>run(load);
