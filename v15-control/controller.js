(() => {
 'use strict';
 const el=id=>document.getElementById(id),slider=el('input'),panel=el('panel'),picture=el('drawing');
 const {min,max,step,start,presets}=model;
 if(![min,max,step,start].every(Number.isFinite)||max<=min||step<=0||start<min||start>max)return;
 const n=Math.round((max-min)/step);
 if(!Number.isSafeInteger(n)||n>10000||n<1||Math.abs(n*step-(max-min))>1e-9)return;
 let value=start,failed=false;
 const original=picture.innerHTML;
 function fallback(){
   failed=true;
   picture.innerHTML=original;
   panel.hidden=true;
   el('notes').open=true;
   el('error').hidden=false;
 }
 Object.assign(slider,{min,max,step});
 function update(v,announce=false){
   if(failed)return;
   try{
   value=Number.isFinite(v)?Math.min(max,Math.max(min,v)):start;
   value=Number((min+Math.round((value-min)/step)*step).toFixed(8));
   const {label,summary,svg}=model.sample(value,innerWidth<680);
   if(typeof svg!=='string'||!svg.startsWith('<svg ')||/NaN|Infinity/.test(svg+' '+label+' '+summary)||
      typeof label!=='string'||!label.trim()||typeof summary!=='string'||!summary.trim())throw Error('Invalid sample');
   picture.innerHTML=svg;
   slider.value=value;
   slider.setAttribute('aria-valuetext',label+'. '+summary);
   el('value').textContent=label;
   el('readout').textContent=summary;
   if(announce)el('notice').textContent=label+'. '+summary;
   }catch(error){fallback()}
 }
 for(const [label,v] of presets){
   const button=document.createElement('button');
   button.textContent=label;
   button.onclick=()=>update(v,true);
   el('buttons').append(button);
 }
 slider.oninput=()=>update(slider.valueAsNumber);
 addEventListener('resize',()=>update(value));
 update(start);
 if(failed)return;
 panel.hidden=false;
 el('notes').open=false;
})();
