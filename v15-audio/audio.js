(() => {
 'use strict';
 const mix = /*AES_MIX*/null;
 const $ = id => document.getElementById('aes-' + id);
 const video = mix.video && document.querySelector(mix.video);
 const live = new Map(), decoded = new Map();
 let ctx, master, enabled=false, voice=true, bed=true, cc=true;
 let time=0, playing=false, trigger=null, waiting=false, raf=0;
 const status = msg => { $('audio-status').textContent = msg; };
 function halt(key) {
   const node = live.get(key);
   if (!node) return;
   live.delete(key);
   node.source.onended = null;
   node.source.stop();
   node.source.disconnect();
   node.gain.disconnect();
 }
 function channel(key, cue, position, volume, loop=false) {
   const buffer = cue && decoded.get(cue.src);
   if (!enabled || !buffer || (!loop && position>=buffer.duration)) {
     halt(key);
     return;
   }
   const rate = key==='trigger' ? 1 : (video && video.playbackRate) || 1;
   let node = live.get(key);
   if (node && (node.cue!==cue || node.rate!==rate ||
       (key!=='trigger' && Math.abs((ctx.currentTime-node.start)*rate-position)>.16))) {
     halt(key);
     node = null;
   }
   if (node) {
     if(node.volume!==volume){
       node.gain.gain.setTargetAtTime(volume,ctx.currentTime,.045);
       node.volume=volume;
     }
     return;
   }
   const source=ctx.createBufferSource(), gain=ctx.createGain();
   source.buffer=buffer;
   source.loop=loop;
   source.playbackRate.value=rate;
   gain.gain.value=volume;
   source.connect(gain).connect(master);
   live.set(key,{source,gain,cue,rate,volume,start:ctx.currentTime-position/rate});
   source.onended=()=>{
     if(live.get(key)?.source!==source) return;
     live.delete(key);
     source.disconnect();gain.disconnect();
     if(key==='trigger'){
       const detail=trigger;
       trigger=null;
       draw();
       window.dispatchEvent(new CustomEvent('aes-audio-ended',{detail}));
     }
   };
   source.start(0, position%buffer.duration);
 }
 const background={src:mix.bed};
 const at = list=>list.find(c=>c.start<=time && time<c.end);
 function draw() {
   const cue=at(mix.cues), fx=at(mix.effects), extra=trigger && mix.triggers[trigger];
   const text=extra ? extra.text : [cue?.text,fx?.text].filter(Boolean).join(' ');
   if($('caption').textContent!==text) $('caption').textContent=text;
   channel('trigger',voice && extra,0,1);
   channel('voice',playing && voice && !extra && cue,time-(cue?.start||0),1);
   channel('effect',playing && !extra && fx,time-(fx?.start||0),.55);
   channel('bed',playing && bed && mix.bed && background,time,(live.has('voice') || live.has('trigger')) ? .10 : .38,true);
 }
 function sync(t,running) {
   if(!Number.isFinite(t)||t<0){playing=false;trigger=null;draw();return;}
   time=t;
   if(running && !playing) trigger=null;
   playing=!!running;
   draw();
 }
 function stop(){trigger=null;draw();}
 function speak(key){
   if(!Object.prototype.hasOwnProperty.call(mix.triggers,key)) return false;
   if(video && !video.paused) video.pause();
   playing=false;
   halt('trigger');
   trigger=key;
   draw();
   return true;
 }
 function update() {
   $('sound').textContent=enabled?'Sound on':'Sound off';
   for(const [key,on] of Object.entries({sound:enabled,voice,bed,cc}))
     $(key).setAttribute('aria-pressed',String(on));
   $('caption').hidden=!cc;
   const volume=Number($('volume').value)/100;
   if(master) master.gain.value=volume;
   if(video){video.muted=!enabled;video.volume=volume;}
   draw();
 }
 function enable() {
   try{
     if(!ctx && Object.keys(mix.files).length){
       ctx=new (window.AudioContext || window.webkitAudioContext)();
       master=ctx.createGain();
       master.connect(ctx.destination);
       for(const [name,raw] of Object.entries(mix.files)){
         const bytes=Uint8Array.from(atob(raw),c=>c.charCodeAt(0));
         ctx.decodeAudioData(bytes.buffer).then(buffer=>{
           decoded.set(name,buffer);draw();
         }).catch(()=>status('Some audio could not play. Use captions.'));
       }
     }
     if(ctx){
       const warning='Audio paused by browser or device. Use captions or try again.';
       ctx.resume().then(()=>{
         if($('audio-status').textContent===warning)status('');
       }).catch(()=>status(warning));
       setTimeout(()=>{
         if(enabled && ctx.state!=='running' && !$('audio-status').textContent)status(warning);
       },1500);
     }
     enabled=true;
   }catch(e){status('Sound unavailable. Use captions.');}
   update();
 }
 $('sound').onclick=()=>{if(!enabled)enable();else{enabled=false;update();}};
 $('voice').onclick=()=>{voice=!voice;update();};
 $('bed').onclick=()=>{bed=!bed;update();};
 $('cc').onclick=()=>{cc=!cc;update();};
 $('volume').oninput=update;
 $('voice').hidden=![...mix.cues,...Object.values(mix.triggers)].some(c=>c.src);
 $('bed').hidden=!mix.bed;
 $('cc').hidden=![...mix.cues,...mix.effects,...Object.values(mix.triggers)].some(c=>c.text);
 cc=!$('cc').hidden;
 if(!video&&!Object.keys(mix.files).length) $('sound').hidden=$('volume').parentElement.hidden=true;
 $('audio').hidden=false;
 window.AESAudio={sync,trigger:speak,stop,enable,state:()=>({enabled,playing,time,trigger,active:[...live.keys()],ducked:(live.has('voice')||live.has('trigger'))&&live.has('bed'),context:ctx?.state})};
 update();
 if(video){
   function follow(event){
     cancelAnimationFrame(raf);
     if(event?.type==='waiting')waiting=true;
     if(['playing','seeked','pause'].includes(event?.type))waiting=false;
     sync(video.currentTime,!waiting&&!video.paused&&!video.ended&&!video.seeking&&video.readyState>=2);
     if(playing)raf=requestAnimationFrame(follow);
   }
   for(const event of ['playing','pause','ended','timeupdate','waiting','seeking','seeked','ratechange','error','emptied'])
     video.addEventListener(event,follow);
   follow();
 }
 window.addEventListener('pagehide',()=>{cancelAnimationFrame(raf);sync(time,false);stop();});
})();
