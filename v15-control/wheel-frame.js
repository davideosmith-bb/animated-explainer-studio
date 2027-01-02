const data={"title": "A race between two wheels", "scenes": [{"id": "wheel", "duration": 10, "title": "Which wheel turns more?", "description": "Both wheels roll the same distance without slipping. The smaller wheel has half the diameter and makes two turns while the larger makes one.", "prompt": "Watch the white marks. Count each return to the ground.", "answer": "Half the diameter means twice as many turns.", "names": ["Large wheel", "Small wheel"]}]};
const total=data.scenes.reduce((n,s)=>n+s.duration,0);
function locate(t){
 for(const s of data.scenes){if(t<s.duration)return [s,Math.max(t,0)];t-=s.duration}
 const last=data.scenes[data.scenes.length-1];return [last,last.duration]
}
function frame(t,mobile=false){
 const [s,u]=locate(t), W=mobile?600:1280,H=mobile?890:720;
 const bg='#FFF4DB',ink='#192C39',rust='#BC421E',jade='#006F65';
 const escape=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
 const text=(x,y,msg,size,c=ink,b=600,a='start')=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="${a}" fill="${c}" font-weight="${b}">${escape(msg)}</text>`;
 const radius=mobile?62:109, distance=2*Math.PI*radius, left=mobile?102:165, right=left+distance;
 const progress=Math.min(1,Math.max(0,(u/s.duration-.1)/.63)),f=progress*progress*(3-2*progress);
 const x=left+f*distance,X=mobile?32:62;
 let out=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="Arial, Liberation Sans, sans-serif">
 <rect width="100%" height="100%" fill="${bg}"/>`;
 out+=text(X,mobile?54:48,'ROLLING WITHOUT SLIPPING',mobile?24:23,rust,700);
 out+=text(X,mobile?118:123,s.title,mobile?44:66,ink,700);
 out+=text(X,mobile?172:167,'Both wheels travel the same distance.',mobile?29:30,ink,400);
 for(let j=0;j<2;j++){
   const R=radius/(1+j),y=mobile?(j?623:360):(j?557:407);
   const color=j?jade:rust, turns=f*(j+1), angle=turns*360,count=Math.floor(turns+1e-10);
   out+=`<path d="M${left} ${y}H${right}" stroke="#9C9687" stroke-dasharray="4 7" stroke-width="4"/>
   <path d="M${left} ${y}H${x}" stroke="${color}" stroke-width="6"/>
   <g transform="translate(${x} ${y-R}) rotate(${angle})">
   <circle r="${R}" fill="${color}"/>
   <circle r="${.86*R}" fill="none" stroke="${bg}" stroke-opacity=".42" stroke-width="2"/>
   <path d="M0 0V${R}" stroke="#fff" stroke-width="${mobile?7:10}"/>
   <circle r="${.14*R}" fill="#fff"/><circle r="${.06*R}" fill="${ink}"/></g>`;
   for(let k=0;k<=j+1;k++){
     const pos=left+distance*k/(1+j);
     out+=`<path d="M${pos} ${y+4}v16" stroke="${color}" stroke-width="3"/>`;
     if(k&&count>=k)out+=`<circle cx="${pos}" cy="${y+20}" r="7" fill="${color}"/>`;
   }
   const cx=mobile?X:1005,cy=mobile?y+71:y-(j?72:124);
   out+=text(cx,cy,s.names[j],mobile?30:31,color,700);
   out+=text(mobile?W-X:cx,mobile?cy:cy+55,count+(count===1?' full turn':' full turns'),mobile?34:38,ink,700,mobile?'end':'start');
 }
 const rule=mobile?742:612;
 out+=`<path d="M${X} ${rule} H${W-X}" stroke="${ink}" stroke-width="2"/>`;
 const copy=f===1?s.answer:s.prompt;
 if(mobile){
   const words=copy.split(' ');let first='';
   while(words.length&&(first+words[0]).length<=29) first+=words.shift()+' ';
   out+=text(X,rule+56,first,31)+text(X,rule+98,words.join(' '),31);
 }else out+=text(X,rule+65,copy,37);
 return out+'</svg>';
}

function fraction(t){
 const p=Math.min(1,Math.max(0,(t/total-.1)/.63));
 return p*p*(3-2*p)
}
function inverse(f){
 if(f<=0)return 0;
 if(f>=1)return total;
 let a=0,b=total;
 for(let i=0;i<48;i++){const m=(a+b)/2;if(fraction(m)<f)a=m;else b=m}
 return b
}
