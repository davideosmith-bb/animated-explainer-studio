// A celestial regulator. All dimensions below refer to a 220-unit dial.
function draw(c,w,h,t,p){
 const pi=Math.PI,T=2*pi,S=Math.sin,C=Math.cos;
 const sat=x=>Math.min(1,Math.max(0,x)),ease=x=>(x=sat(x),x*x*(3-2*x));
 const spin=ease(p/.69),strike=ease((p-.63)/.1),open=ease((p-.70)/.23);
 const r=Math.min(w*.429,h*.274),X=w/2,Y=h*.536,unit=r/220;
 function path(pts,ink,fill,width=1,close=false){
  c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));if(close)c.closePath();
  if(fill){c.fillStyle=fill;c.fill()}if(ink){c.strokeStyle=ink;c.lineWidth=width;c.stroke()}
 }
 function circle(x,y,k,fill,stroke,width=1){c.beginPath();c.arc(x,y,k,0,T);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke()}}
 function grad(g,colors){colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g}
 function mist(x,y,k,color){circle(x,y,k,grad(c.createRadialGradient(x,y,0,x,y,k),[color,'rgba(0,0,0,0)']))}
 const dark='#0b151b',pale='#ffe7a5',brass='#c89148';
 function star(x,y,k,color){path([[x,y-k],[x+k*.16,y-k*.16],[x+k*.74,y],[x+k*.16,y+k*.16],[x,y+k],[x-k*.16,y+k*.16],[x-k*.74,y],[x-k*.16,y-k*.16]],null,color)}
 let seed=817;const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
 c.fillStyle=grad(c.createLinearGradient(0,0,0,h),['#08141e','#113344','#0a2229','#070f18']);c.fillRect(0,0,w,h);
 mist(X,Y,2.2*r,open?'#b8844277':'#b0814144');
 for(let i=0;i<155;i++){
  let x=rnd()*w,y=rnd()*h,sz=rnd(),a=rnd()*T;
  c.globalAlpha=(.3+.25*S(t*.65+a)+open*.35);
  if(i%9===0)star(x,y,sz*5+1,pale);else circle(x,y,sz*1.4+.18,pale)
 }
 c.globalAlpha=1;c.save();c.translate(X,Y);c.scale(unit,unit);
 const metal=grad(c.createLinearGradient(-184,-154,180,162),['#714728','#ffedb2','#b3702e','#ffe7a9','#865025','#ffc873','#6e3f23']);
 const rim=grad(c.createLinearGradient(-175,116,175,-162),['#cd9153','#6b3d14','#ffdb8b','#995e27','#ffe5a2','#a5672b']);
 function gear(x,y,k,N,a,alpha,col){
  c.save();c.translate(x,y);c.rotate(a);c.globalAlpha=alpha;
  let pts=[];
  for(let i=0;i<N;i++)for(let [u,f] of [[0,.91],[.18,1],[.56,1],[.74,.91]]){let q=(i+u)*T/N;pts.push([k*f*C(q),k*f*S(q)])}
  path(pts,col,null,Math.max(1,k*.052),true);
  circle(0,0,k*.80,null,col,k*.074);
  for(let i=0;i<6;i++){c.rotate(T/6);path([[-k*.08,k*.16],[-k*.036,k*.78],[k*.036,k*.78],[k*.08,k*.16]],null,col)}
  circle(0,0,k*.23,dark,col,k*.068);circle(0,0,k*.10,col);c.restore()
 }
 for(let sign of [-1,1]){
  c.save();c.scale(sign,1);
  gear(365,46,140,48,t*.032+spin*2,.31,brass);
  gear(257,-113,63,20,-t*.077-spin*4.8,.42,'#d7ac70');
  gear(552,-90,99,34,-t*.045-spin*2.82,.18,brass);
  for(let j=0;j<4;j++){
   c.beginPath();c.moveTo(110,182+j*3);c.bezierCurveTo(325,252+j*6,250,-17+j*14,560,6+j*6);c.strokeStyle='#bb945657';c.lineWidth=1.1;c.stroke()
  }
  for(let i=0;i<3;i++){circle(0,0,231+i*11,null,'#e7bf703b',.9);star(236+i*10,0,5,pale)}
  c.restore()
 }
 c.shadowColor='#000b';c.shadowBlur=r*.13;circle(0,0,220,dark);c.shadowBlur=0;
 circle(0,0,220,metal);circle(0,0,215,'#58371f');circle(0,0,212,rim);circle(0,0,203,dark,pale,1.2);
 circle(0,0,198,grad(c.createRadialGradient(0,0,20,0,0,203),['#09232d','#124253','#091921']),brass,1.8);
 for(let j=0;j<120;j++){
  c.rotate(T/120);circle(0,-208,1.33,j%2?'#744c26':pale);
  if(j%2)continue;let major=(j%10===0);
  path([[0,-193],[0,major?-179:-186]],major?pale:brass,null,major?2.4:1.2)
 }
 c.font='23px Georgia,serif';c.textAlign='center';c.textBaseline='middle';
 for(let i=0;i<12;i++){
  let a=i*pi/6,x=160*S(a),y=-160*C(a);
  if(p>0&&p<.73&&spin*12>=i)mist(x,y,30,'#ffb232a0');
  c.fillStyle=pale;c.fillText(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI'][i],x,y+1)
 }
 circle(0,0,143,null,brass,1);circle(0,0,137,dark,rim,5);
 c.save();c.beginPath();c.arc(0,0,134,0,T);c.clip();
 for(const [x,y,k,n,d] of [[-70,-48,63,28,1],[32,-75,47,21,-1],[87,4,53,24,1],[23,82,52,23,-1],[-72,62,49,22,1],[1,7,35,16,-1]]){
  gear(x,y,k,n,(t*.09+spin*4*pi)*d*28/n,.84,metal)
 }
 c.restore();
 for(let a=0;a<8;a++){c.rotate(pi/4);circle(0,-139,4,'#613b1b',pale);path([[-2,-140],[2,-138]],pale)}
 if(open<1){
  c.save();c.globalAlpha=1-open;
  function hand(angle,L,d){c.save();c.rotate(angle);c.shadowColor='#000';c.shadowBlur=6;path([[0,-L],[d,-L+24],[d*.45,-L+32],[d,23],[0,45],[-d,23],[-d*.45,-L+32],[-d,-L+24]],'#85521e',pale,1,true);c.restore()}
  hand((11.84+.16*spin)*T/12,116,9);hand((-.19+1.19*spin)*T,175,6);
  c.rotate(spin*T*2);circle(0,0,40,metal);circle(0,0,34,'#123c43',pale,2);
  mist(0,0,50+5*S(t*2),'#ffb13988');star(0,0,29,pale);circle(0,0,6,'#fff6d5');c.restore()
 }
 if(strike>0&&open<1){c.globalAlpha=(1-open)*strike;mist(0,0,320,'#fff0bb');c.globalAlpha=1}
 if(open>0){
  c.save();c.beginPath();c.arc(0,0,134*open,0,T);c.clip();
  circle(0,0,135,grad(c.createLinearGradient(0,-135,0,135),['#0a1a2a','#134a56','#22636a','#cd934a']));
  for(let j=0;j<58;j++){let x=rnd()*255-128,y=rnd()*198-134;circle(x,y,.5+rnd()*1.15,pale)}
  circle(0,-70,27,pale);circle(10,-78,26,'#10303e');
  for(let i=0;i<6;i++)star(57*C(i*pi/3),-70+25*S(i*pi/3),4+2*S(i+t),pale)
  c.font='bold 78px Georgia,serif';c.fillStyle='#fff1c9';c.fillText('2027',0,15);
  for(let i=0;i<8;i++){c.beginPath();c.moveTo(-140,67+8*i);c.bezierCurveTo(-40,28+8*i+4*S(t),23,95+8*i,141,57+8*i);c.strokeStyle=pale;c.lineWidth=1.2;c.stroke()}
  c.restore();circle(0,0,134*open,null,metal,3)
 }
 if(p>.65)for(let i=0;i<86;i++){
  let a=rnd()*T,z=rnd(),f=sat((p-.65)/.35),k=120+(128+z*220)*(1-(1-f)**3);
  c.globalAlpha=f*(1-.55*f);star(C(a)*k,S(a)*k+f*40,2+5*z+S(t*2+a),pale)
 }
 c.restore();return {x:X,y:Y,r:Math.max(28,unit*(open>.95?106:43))}
}
