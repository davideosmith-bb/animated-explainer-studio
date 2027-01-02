/* Optional AES finite-video adapter. The host owns its controls and editorial content. */
function mountChapters(video,chapters,notify){
  'use strict';
  if(!Array.isArray(chapters)||!chapters.length||typeof notify!=='function')
    throw new TypeError('Provide an ordered chapter list and a state listener');
  const stops=chapters.map(c=>c&&c.start);
  if(stops.some((v,i)=>!Number.isFinite(v)||v<0||(i>0&&v<=stops[i-1])))
    throw new RangeError('Use distinct, increasing chapter starts in seconds');

  const duration=()=>Number.isFinite(video.duration)&&video.duration>0?video.duration:0;
  const clamp=t=>Math.max(0,Math.min(t,duration()||Infinity));
  let pending=null,item=null,prior=0,last=null,dead=false,revision=0,requested=false;
  let changing=false;
  function time(){
    return clamp(pending===null?(Number.isFinite(video.currentTime)?video.currentTime:0):pending);
  }
  function publish(){
    if(dead||changing)return;
    const t=time();
    let index=0;
    while(index+1<stops.length&&stops[index+1]<=t)index++;
    const next={index,time:t,duration:duration(),playing:!item&&!video.paused&&!video.ended,item};
    if(last&&Object.keys(next).every(k=>next[k]===last[k]))return;
    last=next;
    notify({...next});
  }
  function position(seconds){
    pending=clamp(seconds);
    if(!duration()||video.readyState===0)return;
    // Consume only the latest desired time, never an older seeked event's position.
    const target=pending;
    pending=null;
    if(video.currentTime!==target)video.currentTime=target;
  }
  function halt(){
    revision++;
    requested=false;
    video.pause();
  }
  function change(action){
    if(dead||changing)return;
    changing=true;
    try{action()}finally{changing=false}
    publish();
  }
  function pause(){change(halt)}
  function seek(seconds){
    if(!Number.isFinite(seconds))return;
    change(()=>{
      if(item){halt();item=null}
      position(seconds);
    });
  }
  function skip(seconds){if(Number.isFinite(seconds))seek(time()+seconds)}
  function jump(index){if(Number.isInteger(index)&&index>=0&&index<stops.length)seek(stops[index])}

  function inspect(target){
    if(!target||!Number.isFinite(target.at)||target.at<0||target===item)return;
    change(()=>{
      if(!item)prior=time();
      halt();
      item=target;
      position(target.at);
    });
  }
  function restore(){
    if(!item)return;
    halt();
    item=null;
    position(prior);
  }
  function close(){if(item)change(restore)}

  function play(){
    if(dead||changing)return Promise.resolve(false);
    if(!item&&!video.paused&&!video.ended)return Promise.resolve(true);
    let attempt,token;
    change(()=>{
      restore();
      if(video.ended||duration()&&time()>=duration())position(0);
      token=++revision;
      requested=true;
      // Call synchronously within the user's activation, including on mobile.
      try{attempt=video.play()}catch(error){attempt=Promise.reject(error)}
    });
    return Promise.resolve(attempt).then(()=>{
      if(dead)return false;
      if(token!==revision){
        if(!requested&&!video.paused)video.pause();
        return false;
      }
      publish();
      return !video.paused;
    },()=>{
      if(!dead&&token===revision){requested=false;publish()}
      return false;
    });
  }

  function sync(event){
    if(dead||changing)return;
    const type=event.type;
    if((type==='loadedmetadata'||type==='durationchange'||type==='canplay')&&pending!==null){
      change(()=>position(pending));
      return;
    }
    if(type==='error'||type==='emptied'){
      revision++;
      requested=false;
      pending=null;
      item=null;
    }
    if(type==='ended'||(type==='pause'&&video.paused))requested=false;
    if(item&&!video.paused){pause();return}
    publish();
  }
  const events=['loadedmetadata','durationchange','canplay','play','playing','pause',
                'timeupdate','seeking','seeked','ended','error','emptied'];
  function destroy(){
    if(dead)return;
    dead=true;
    revision++;
    for(const event of events)video.removeEventListener(event,sync);
  }
  for(const event of events)video.addEventListener(event,sync);
  publish();
  return {play,pause,skip,seek,jump,inspect,close,destroy};
}
