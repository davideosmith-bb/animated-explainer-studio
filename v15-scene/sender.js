const hosted=/^https?:$/.test(location.protocol),mq=matchMedia('(prefers-reduced-motion: reduce)');
function clean(raw){
 const s=(raw||'').normalize('NFC').trim().replace(/ +/g,' ');
 return Array.from(s).length<=28&&/^[\p{L}\p{N}][\p{L}\p{M}\p{N} .’'&-]*$/u.test(s)?s:''
}
function readSender(){const given=new URLSearchParams(location.hash.slice(1)).getAll("from");return clean(given.length===1?given[0]:given.length?"":original.dataset.sender)}
addEventListener("hashchange",()=>{sender=readSender();refresh();if(dlg.open){input.value=sender;preview()}});
let sender=readSender(),paused=false;
const target=get('target'),go=get('go'),reset=get('reset'),stage=get('stage'),dlg=get('personal'),input=get('name'),pause=get('pause');
function refresh(){
 get('from').textContent=sender?'From '+sender:'';
 get('from').hidden=stage.dataset.state!=='complete'||!sender;
 get('edit').textContent=sender?'Edit name':'Add a name'
}
let held=false,started=0;
function labels(){
 const active=stage.dataset.state==='running',done=stage.dataset.state==='complete';
 go.textContent=active?(held?'Resume':'Pause'):done?'Replay':spec.prompt;
 target.setAttribute('aria-label',active?go.textContent+' animation':done?'Replay greeting':spec.prompt);
 pause.hidden=mq.matches||active;
 pause.textContent=paused?'Background on':'Background off';
 stage.classList.toggle('paused',held||(!active&&paused));
 stage.classList.toggle('held',held);
}
function toggle(){
 if(stage.dataset.state!=='running')return;
 held=!held;controller.pauseMotion(held);labels()
}
function onState(s){
 held=false;
 if(s==='running')started=performance.now();
 stage.dataset.state=s;
 const done=s==='complete',busy=s==='running',failed=s==='error';
 get('pre').textContent=done||failed?'2027':'Welcome  ·  2027';
 get('title').textContent=done||failed?'Happy New Year!':spec.title;
 get('message').hidden=!done&&!failed;
 get('message').textContent=spec.message;
 target.hidden=failed;get('dock').hidden=failed;
 labels();reset.hidden=!done&&!busy;
 refresh();
}
const controller=mountScene({canvas:document.querySelector('canvas'),button:target,draw,duration:spec.duration,onState,onToggle:toggle});
go.onclick=()=>{if(stage.dataset.state==='running')toggle();else controller.replay()};
stage.addEventListener('click',e=>{
 if(stage.dataset.state==='running'&&!e.target.closest('button,#dock')&&performance.now()-started>300)toggle()
});
reset.onclick=()=>{controller.reset();go.focus({preventScroll:true})};
function motion(){
 controller.pauseAmbient(paused);labels()
}
pause.onclick=()=>{paused=!paused;motion()};
if(mq.addEventListener)mq.addEventListener('change',motion);motion();
function url(){
 const link=new URL(location.origin+location.pathname);
 link.hash='from='+encodeURIComponent(clean(input.value));return link.href
}
function preview(){
 const n=clean(input.value),bad=!!input.value.trim()&&!n;
 get('feedback').textContent=bad?'Use up to 28 letters or numbers, with spaces or simple punctuation.':'';
 get('preview').textContent='Happy New Year!'+(n?' From '+n:'');
 for(const id of ['save','copy','share','download'])get(id).disabled=bad;
 if(hosted)get('link').value=url()
}
get('edit').onclick=()=>{
 if(stage.dataset.state==='running'&&!held)toggle();
 input.value=sender;get('web').hidden=!hosted;get('local').hidden=hosted;get('share').hidden=!navigator.share;
 preview();dlg.showModal()
};
input.oninput=preview;
get('close').onclick=()=>dlg.close();
get('save').onclick=()=>{sender=clean(input.value);refresh();dlg.close();if(stage.dataset.state==='idle')controller.replay()};
get('download').onclick=()=>{
 const page=original.cloneNode(true);page.dataset.sender=clean(input.value);
 const blob=new Blob(['<!doctype html>',page.outerHTML],{type:'text/html;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='New-Year-2027-'+spec.id+'.html';a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 get('feedback').textContent='If your browser permits downloads, check your saved files.'
};
get('copy').onclick=async()=>{try{await navigator.clipboard.writeText(url());get('feedback').textContent='Link copied.'}
 catch{get('link').select();get('feedback').textContent='Copy the selected link manually.'}};
get('share').onclick=async()=>{try{await navigator.share({title:spec.title,url:url()})}
 catch(e){if(e.name!=='AbortError')get('feedback').textContent='Sharing unavailable. Use Copy link.'}};
