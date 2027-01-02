/* AES object interaction. Trusted local drawing, native activation, no framework. */
function mountScene(options){
  'use strict';
  const {canvas,button,draw,duration,onState=()=>{},onToggle}=options;
  const canToggle=typeof onToggle==='function';
  let frozen=false,lastActivation=-Infinity;
  const view=canvas.ownerDocument.defaultView,doc=canvas.ownerDocument;
  const motion=view.matchMedia('(prefers-reduced-motion: reduce)');
  const clock=()=>view.performance.now();
  let context,observer,job=null,disposed=false,visible=!doc.hidden;
  let state='idle',last=clock(),ambient=0,elapsed=0,paused=false,reduced=motion.matches;
  const originalStyle=button.getAttribute('style');
  const originalDisabled=button.getAttribute('aria-disabled');
  const restore=(key,old)=>old===null?button.removeAttribute(key):button.setAttribute(key,old);

  function cancel(){
    if(job!==null)view.cancelAnimationFrame(job);
    job=null;
  }

  function destroy(){
    if(disposed)return;
    disposed=true;
    cancel();
    if(observer)observer.disconnect();
    view.removeEventListener('resize',resize);
    doc.removeEventListener('visibilitychange',visibility);
    if(motion.removeEventListener)motion.removeEventListener('change',preference);
    else motion.removeListener(preference);
    button.removeEventListener('click',activate);
    restore('style',originalStyle);
    restore('aria-disabled',originalDisabled);
  }

  function fail(){
    destroy();
    button.setAttribute('aria-disabled','true');
    state='error';
    onState(state);
  }

  function advance(){
    const now=clock(),delta=Math.max(0,now-last);
    last=now;
    if(!visible||reduced||frozen)return;
    if(!paused)ambient+=delta;
    if(state==='running')elapsed=Math.min(duration,elapsed+delta);
  }

  function paint(w,h){
    // Bound the backing store even on a high-density display or at large zoom.
    const density=Number(view.devicePixelRatio);
    const ratio=Math.min(Number.isFinite(density)&&density>0?density:1,3,
                         4096/Math.max(w,h),Math.sqrt(8000000/(w*h)));
    const W=Math.max(1,Math.floor(w*ratio)),H=Math.max(1,Math.floor(h*ratio));
    if(canvas.width!==W)canvas.width=W;
    if(canvas.height!==H)canvas.height=H;
    let target;
    context.save();
    try{
      context.setTransform(W/w,0,0,H/h,0,0);
      context.clearRect(0,0,w,h);
      context.beginPath();
      target=draw(context,w,h,ambient/1000,elapsed/duration);
    }finally{context.restore()}
    const {x,y,r}=target;
    if(![x,y,r].every(Number.isFinite)||r<=0||x<0||x>w||y<0||y>h)
      throw new RangeError('Expected a visible object centre and positive radius');
    const size=Math.min(w,h,Math.max(44,2*r));
    const centre=(pos,limit)=>Math.max(size/2,Math.min(limit-size/2,pos));
    const left=(canvas.offsetLeft+centre(x,w))+'px',top=(canvas.offsetTop+centre(y,h))+'px';
    if(button.style.left!==left)button.style.left=left;
    if(button.style.top!==top)button.style.top=top;
    if(button.style.width!==size+'px')button.style.width=button.style.height=size+'px';
  }

  function update(notify=false){
    if(disposed)return;
    if(state==='running'&&(reduced||elapsed>=duration)){
      elapsed=duration;
      state='complete';
      notify=true;
    }
    const w=canvas.clientWidth,h=canvas.clientHeight;
    try{
      if(w>0&&h>0)paint(w,h);
    }catch(_){fail();return}
    if(notify){
      button.setAttribute('aria-disabled',String(state==='running'&&!canToggle));
      onState(state);
    }
    if(disposed)return;
    if(visible&&!reduced&&!frozen&&w>0&&h>0&&(!paused||state==='running')){
      if(job===null)job=view.requestAnimationFrame(tick);
    }else cancel();
  }

  function tick(){job=null;advance();update()}
  function resize(){advance();update()}
  function visibility(){advance();visible=!doc.hidden;update()}
  function preference(){advance();reduced=motion.matches;update()}

  function replay(){
    if(disposed)return;
    advance();
    elapsed=0;
    frozen=false;
    lastActivation=last;
    state='running';
    if(reduced){
      button.setAttribute('aria-disabled',String(!canToggle));
      onState('running');
    }
    update(true);
  }
  function activate(event){
    event.preventDefault();
    if(disposed)return;
    const now=clock();
    // Native keyboard and assistive activations have detail zero.
    if(canToggle&&event.detail!==0&&now-lastActivation<300)return;
    if(state!=='running')replay();
    else if(canToggle){
      lastActivation=now;
      onToggle();
    }
  }
  function reset(){
    if(disposed)return;
    ambient=elapsed=0;
    frozen=false;
    lastActivation=-Infinity;
    last=clock();
    state='idle';
    update(true);
  }
  function pauseAmbient(value){
    if(disposed)return;
    advance();
    paused=Boolean(value);
    update();
  }

  function pauseMotion(value){
    if(disposed)return;
    advance();
    frozen=Boolean(value);
    update();
  }
  // Seek the action clock only. Preserve ambient time and either pause flag.
  function seek(seconds){
    if(disposed||!Number.isFinite(seconds))return;
    advance();
    const previous=state;
    elapsed=Math.max(0,Math.min(duration,seconds*1000));
    state=elapsed===duration||reduced?'complete':'running';
    if(reduced)elapsed=duration;
    update(previous!==state);
  }

  const api={replay,reset,pauseAmbient,pauseMotion,seek,destroy};
  try{
    context=canvas.getContext('2d');
    if(!context||typeof draw!=='function'||!Number.isFinite(duration)||duration<=0)
      throw new TypeError('A drawing context, draw function and positive duration are required');
    Object.assign(button.style,{position:'absolute',transform:'translate(-50%, -50%)',
      margin:'0',padding:'0',boxSizing:'border-box',touchAction:'manipulation'});
    button.addEventListener('click',activate);
    view.addEventListener('resize',resize);
    doc.addEventListener('visibilitychange',visibility);
    if(motion.addEventListener)motion.addEventListener('change',preference);
    else motion.addListener(preference);
    if(view.ResizeObserver){
      observer=new view.ResizeObserver(resize);
      observer.observe(canvas);
    }
  }catch(_){fail();return api}
  reset();
  return api;
}
