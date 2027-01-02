function draw(ctx,w,h,t,p){
 const c=ctx,T=Math.PI*2,{sin,cos,abs,pow}=Math,u=Math.min(w/430,h/670),clip=x=>Math.min(1,Math.max(0,x)),ease=x=>clip(x)**2*(3-2*clip(x));
 const rand=k=>{let v=sin(k*67.8+23.14)*73624.32;return v-Math.floor(v)};
 function grad(y,b,...colors){const g=c.createLinearGradient(0,y,0,b);colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));return g}
 function blob(x,y,rx,ry,color){c.beginPath();c.ellipse(x,y,rx,ry,0,0,T);c.fillStyle=color;c.fill()}
 function glow(x,y,r,col){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,col.slice(0,7)+'00');c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)}
 function path(color,start,...segments){c.fillStyle=color;c.beginPath();c.moveTo(...start);for(const a of segments)if(a.length===6)c.bezierCurveTo(...a);else c.lineTo(...a);c.closePath();c.fill()}
 function ln(color,size,x,y,X,Y){c.strokeStyle=color;c.lineWidth=size;c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke()}
 c.save();c.lineCap='round';
 const travel=ease(p),sea=h*.674;
 c.fillStyle=grad(0,sea,'#062d3b','#144353','#855d70','#e98369','#ffce85');c.fillRect(0,0,w,h);
 const sun=w*(.275-.04*travel),sy=h*(.554+.03*travel);
 glow(sun,sy,.46*h,'#ffb74f70');
 for(let i=0;i<70;i++){let x=w*rand(i),y=rand(i+125)*h*.4;blob(x,y,u*.95,u*.95,'#ffeed748')}
 for(let j=0;j<4;j++)blob(sun,sy,(62+j*22)*u,(62+j*22)*u,'#ffd2860b');
 blob(sun,sy,48*u,48*u,'#ffe6ac');
 // Soft, irregular trade-wind cloud banks.
 for(let j=0;j<11;j++){
  const x=(rand(54+j)-.13)*w-(travel*.065*w),y=(.32+rand(92+j)*.24)*h,k=(.25+rand(48+j))*u;
  c.save();c.translate(x,y);c.scale(k,k);
  path(j%2?'#fec28660':'#724e6850',[-99,0],[-40,-2,-21,-15,2,-6],[10,-24,42,-26,59,-6],[82,-10,119,-4,158,2],[60,5,2,3,-99,0]);
  ln('#ffcf9980',1,-61,4,110,4);c.restore()
 }
 c.fillStyle=grad(sea,h,'#d19178','#924d5d','#234654','#062e38');c.fillRect(0,sea,w,h-sea);
 // Glints track the setting sun.
 for(let j=0;j<165;j++){
  let a=rand(j+268),k=rand(j+475),x=sun+(k-.5)*(100+65*a)*u,y=sea+a*.21*h;
  ln('#ffe0a44c',u*(.65+rand(j)),x,y,x+(2.1+sin(t*2+j))*8*u,y)
 }
 for(let j=0;j<128;j++){let a=rand(j+60),x=rand(1030+j)*w,y=sea+a*.32*h;ln('#ffe8bb29',u,x,y,x+16*u,y)}
 // Layered coastal ridges recede and drift with changing perspective.
 function hill(side,y,reach,depth,col,seed){
  c.save();if(side){c.translate(w,0);c.scale(-1,1)}
  const L=w*reach+u*travel*(side?22:-24);
  c.fillStyle=col;c.beginPath();c.moveTo(-1,y);
  for(let j=0;j<=55;j++){
   const f=j/55;c.lineTo(L*f,y-depth*(1-f)*(.78+.18*sin(f*7+seed)+.065*sin(f*23+seed)+.05*rand(seed+j)))
  }c.lineTo(L+3*u,y);c.lineTo(-1,y);c.closePath();c.fill();
  c.restore()
 }
 hill(true,sea,.82,h*.178,'#aa6164',8);
 hill(false,sea+2*u,.4,h*.13,'#b56659',18);
 hill(true,sea+8*u,.58,h*.137,'#77475a',28);
 hill(false,sea+18*u,.26,h*.118,'#6a4252',85);
 hill(true,sea+37*u,.42,h*.126,'#3a4155',19);
 for(let j=0;j<24;j++){
  const f=rand(539+j),x=w-f*w*.31+travel*9*u,y=sea+(18+14*rand(j))*u;
  const z=.3+.46*rand(34+j);
  c.save();c.translate(x,y);c.scale(u*z,u*z);
  path('#43374a',[-11,0],[-11,-12],[7,-12],[7,0]);path('#ee9e6a',[-14,-12],[-3,-20],[11,-12]);
  c.fillStyle='#ffde93';c.fillRect(-6,-8,5,5);c.restore();
  if(j%2===0)glow(x,y-u,10*u,'#ffe9a246')
 }
 // Feathery fronds and sweeping foliage frame the bay.
 function palm(x,y,z,tilt,col){
  c.save();c.translate(x,y);c.scale(z,z);c.rotate(tilt);
  path(col,[-9,0],[0,-45,31,-118,5,-164],[39,-122,12,-47,10,0]);
  c.translate(6,-162);c.rotate(.022*sin(t*.97+x));
  for(let j=0;j<11;j++){
    const theta=j*T/11,dx=cos(theta)*(84+24*rand(j)),dy=sin(theta)*59+36;
    if(j===3||j===2)continue;
    const pt=f=>[dx*f,dy*f-(29+15*rand(j))*4*f*(1-f)];
    for(let i=0;i<19;i++){
     const f=i/19,a=pt(f),b=pt(f+.065),l=sin(f*Math.PI)*22;
     ln(col,2.65,...a,...b);path(col,a,b,[a[0]+dx*.08,a[1]+l+4])
    }
  }c.restore()
 }
 palm(w*.988+10*u*travel,h*.89,1.40*u,-.245,'#36364a');
 palm(w*.012-w*.02*travel,h*.90,1.1*u,.118,'#163645');
 hill(false,h,.88,h*.24,'#132f3e',9);hill(true,h,.76,h*.238,'#0b2c38',27);
 path('#082734',[0,h],[0,h*.86],[w*.32,h*.907,w*.54,h*.935,w,h*.832],[w,h]);
 for(let j=0;j<30;j++){
  const x=(j%2?w:0)+(j%2?-1:1)*rand(305+j)*w*.22,y=h*(.955-.06*rand(j)),z=(.42+rand(j+105))*u;
  c.save();c.translate(x,y);c.rotate((rand(j)-.5)*2.3+.045*sin(j+t));c.scale(z,z);
  path(j%3?'#0c3640':'#18474a',[0,0],[-27,-25,-15,-50,4,-86],[4,-51,25,-18,0,0]);ln('#082d39',1.2,0,0,3,-62);c.restore()
 }
 function lamp(x,y,z,a,main){
  c.save();c.translate(x,y);c.rotate(a);c.scale(z,z);
  glow(0,0,140,'#ffa33757');glow(0,0,84,'#ffad4155');
  const g=grad(-58,58,'#c84836','#ff8851','#ffd783','#ffed9c','#e57438');
  path(g,[-26,-49],[-44,-42,-49,-8,-27,48],[-19,57,21,57,27,48],[49,-8,44,-42,26,-49],[15,-55,-15,-55,-26,-49]);
  path('#ffd87087',[-9,-52],[-21,-22,-13,24,-7,51],[7,51],[13,24,21,-22,9,-52]);
  glow(0,21,37,'#fff7bbfe');
  if(main){
   c.strokeStyle='#a22d263a';c.lineWidth=1.35;
   for(let j=-2;j<=2;j++){c.beginPath();c.moveTo(10*j,-50);c.quadraticCurveTo(18*j,-18,10*j,49);c.stroke()}
   for(let j=-4;j<=4;j++)ln('#b3432738',1,-(39-j*j*.48),j*10,(39-j*j*.48),j*10);
   c.save();c.translate(0,-4);
   for(let i=0;i<8;i++){c.rotate(Math.PI/4);path('#aa432fab',[0,-24],[3,-9],[0,-4],[-3,-9])}
   blob(0,0,3,3,'#b03e2c');c.restore();
   for(let j of [-1,1]){let r=9*sin(t*2+j);path('#c5422c',[j*11,49],[j*16,49],[j*19+r,67,j*4+r,75,j*15+r,92],[j*6+r,85],[j*6+r,71,j*15+r,67,j*11,49])}
  }
  blob(0,-48,26,5,'#de6240');blob(0,-48,21,3,'#f9aa54');
  blob(0,49,27,6,'#94342a');blob(0,48,23,4,'#ffe19a');
  c.restore()
 }
 for(let j=0;j<15;j++){
  const v=ease((p-.06-j*.028)/.59);if(v===0)continue;
  let x=w*(.08+rand(777+j)*.82)+u*21*sin(j+v*3),y=h*(.75-v*(.16+.25*rand(131+j)))+u*3*sin(t+j);
  c.globalAlpha=ease(v*4);lamp(x,y,u*(.08+rand(380+j)*.19),.14*sin(t+j),false);c.globalAlpha=1
 }
 const X=w*(.506+.163*travel-.067*sin(Math.PI*2*travel)) +u*4*sin(.87*t);
 const Y=h*(.64-.28*travel)+u*3*sin(t*1.54),z=u*(1.04-.50*travel);
 for(let j=0;j<26;j++){
   let f=(t*.17+rand(191+j))%1,x=X+u*((rand(121+j)-.5)*113+22*sin(f*4+j)),y=Y-u*(20+110*f);
   c.globalAlpha=sin(f*Math.PI)*.83;blob(x,y,u*1.25,u*1.6,'#fff5ab')
 }
 c.globalAlpha=1;
 lamp(X,Y,z,-.09+.06*sin(t*1.75)+.16*sin(travel*T),true);
 c.restore();return {x:X,y:Y,r:Math.max(27,53*z)}
}
