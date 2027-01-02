// Optional trusted drawing, mounted once so a selection change preserves edits.
const chapter=chapters.find(c=>c.explore),box=q('scene-box'),launch=q('try');
if(chapter&&box&&typeof box.showModal==='function'&&typeof window.aesShow==='function'){
 const spec=chapter.explore;
 let at=0,active=false;
 q('scene-title').textContent=spec.title;
 launch.textContent=spec.invite;
 const adapter=mountExploration(api,v,chapter.items,i=>{
   if(i<0){
    active=false;
    if(box.open)box.close();
    return q('play')
   }
   active=true;
   const item=chapter.items[i];
   q('evidence').href=item.url;
   q('evidence').setAttribute('aria-label',item.source+' (online, opens in another tab)');
   q('saved-time').textContent='Film paused · '+stamp(at);
   if(!box.open)box.showModal();
   window.aesShow(spec.keys[i]);
   return null
 });
 window.aesSelect=key=>{
  const i=spec.keys.indexOf(key);
  if(active&&i>=0)adapter.select(i)
 };
 function enter(i){
  if(state.item)api.close();
  at=v.currentTime;
  adapter.enter(i)
 }
 inspectItem=(c,t)=>c===chapter?enter(c.items.indexOf(t)):api.inspect(t);
 launch.hidden=false;launch.onclick=()=>enter(0);
 q('return-film').onclick=()=>adapter.close();
 q('continue').onclick=()=>adapter.resume().then(playbackResult);
 document.addEventListener('aes-media-error',()=>adapter.close());
 box.addEventListener('cancel',e=>{e.preventDefault();adapter.close()});
 document.addEventListener('keydown',e=>{
  if(active&&e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();adapter.close()}
 },true)
}
