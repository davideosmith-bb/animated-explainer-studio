/* Optional in-place detail adapter. The caller owns the scene, controls and media. */
function mountExploration(api,video,items,render){
  'use strict';
  if(!api||!video||!Array.isArray(items)||typeof render!=='function'||
     ['inspect','close','play','pause'].some(k=>typeof api[k]!=='function'))
    throw new TypeError('Supply the chapter controller, its video, chapter items and a renderer');
  const doc=video.ownerDocument,view=doc&&doc.defaultView;
  let index=-1,opener=null,dead=false,busy=false;

  function focus(target){
    if(!target||target===doc?.body||target.isConnected===false||target.disabled||
       typeof target.focus!=='function'||target.closest?.('[hidden],[inert]'))return false;
    target.focus({preventScroll:true});
    return !doc||doc.activeElement===target;
  }
  function show(i){
    if(dead||busy||!Number.isInteger(i)||i<0||i>=items.length||i===index)return false;
    const item=items[i];
    if(!item||!Number.isFinite(item.at)||item.at<0||
       (Number.isFinite(video.duration)&&video.duration>0&&item.at>=video.duration))return false;
    busy=true;
    const first=index===-1;
    if(first)opener=doc?.activeElement;
    try{
      index=i;
      api.inspect(item);
      const target=render(i);
      // Leave a still-connected tab or selector focused when changing details.
      if(first||!doc?.activeElement||doc.activeElement===doc.body)focus(target);
      return true;
    }catch(error){
      index=-1;
      api.close();
      try{render(-1)}catch(_){}
      focus(opener);
      opener=null;
      throw error;
    }finally{busy=false}
  }

  function close(){
    if(dead||busy||index<0)return false;
    busy=true;
    index=-1;
    try{
      api.close();
      const fallback=render(-1);
      if(!focus(opener))focus(fallback);
      return true;
    }finally{busy=false;opener=null}
  }
  function resume(){
    // Keep play in the original gesture. A rejected request must not reopen a detail.
    if(!close())return Promise.resolve(false);
    return api.play();
  }
  function hold(){
    if(!dead&&!busy&&index>=0)api.pause();
  }
  function destroy(){
    if(dead)return;
    try{close()}finally{
      dead=true;
      doc?.removeEventListener('visibilitychange',hold);
      view?.removeEventListener('pagehide',hold);
      view?.removeEventListener('pageshow',hold);
    }
  }
  doc?.addEventListener('visibilitychange',hold);
  view?.addEventListener('pagehide',hold);
  view?.addEventListener('pageshow',hold);
  return {enter:show,select:show,close,resume,destroy};
}
