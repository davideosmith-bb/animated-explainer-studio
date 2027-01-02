function draw(ctx,w,h,t,p){
 const c=ctx,T=Math.PI*2,u=Math.min(w/430,h/670),Yside=h<=540&&w>=h*1.2,X=w*(Yside?.385:.305),Y=h*.422,H=h*.685;
 const {sin,cos,pow,abs}=Math, rnd=i=>{const n=sin(i*81.718+93.83)*31769.448;return n-Math.floor(n)},clip=z=>Math.max(0,Math.min(1,z)),ease=z=>clip(z)**2*(3-2*clip(z));
 function grad(a,b,colors){let g=c.createLinearGradient(0,a,0,b);colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g}
 function dot(x,y,r,col){c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,T);c.fill()}
 function glow(x,y,r,col){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,col.slice(0,7)+'00');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}
 function line(col,width,...a){c.strokeStyle=col;c.lineWidth=width;c.beginPath();c.moveTo(a[0],a[1]);for(let i=2;i<a.length;i+=2)c.lineTo(a[i],a[i+1]);c.stroke()}
 function poly(col,...a){c.fillStyle=col;c.beginPath();c.moveTo(a[0],a[1]);for(let i=2;i<a.length;i+=2)c.lineTo(a[i],a[i+1]);c.closePath();c.fill()}
 function rect(x,y,b,d,col){c.fillStyle=col;c.fillRect(x,y,b,d)}
 c.save();c.lineCap='round';
 rect(0,0,w,h,grad(0,H,['#061127','#0a193a','#132c56','#286780','#7ca5a4']));
 glow(w*.83,h*.51,Math.min(w*.5,h*.42),'#2daed038');
 for(let i=0;i<165;i++){let x=rnd(i)*w,y=rnd(i+240)*h*.545,z=rnd(400+i);c.globalAlpha=(.35+.3*sin(t*(1+z)+i)+.26*z)*(y<h*.26?.38:1);dot(x,y,(.4+z*z*1.18)*u,i%5?'#dcf9ff':'#ffcc8f');if(i%21===0){line('#cffaff',u*.7,x-4*u,y,x+4*u,y);line('#cffaff',u*.7,x,y-5*u,x,y+5*u)}}
 c.globalAlpha=1;
 const mx=w*.827,my=h*.316;
 glow(mx,my,84*u,'#b9e8fa45');
 c.save();c.translate(mx,my);c.scale(u,u);c.rotate(-.4);
 c.fillStyle='#ffefbc';c.beginPath();c.arc(0,0,18,1.04,5.24);c.bezierCurveTo(-7,-8,-7,10,9,15.5);c.fill();c.restore();
 // Lower bands of sea mist hang below the first headland.
 for(let j=0;j<10;j++){let x=rnd(601+j)*w,y=h*(.45+.12*rnd(650+j));line('#d4f5dc24',u*(.5+2*rnd(j)),x-27*u,y,x+45*u,y)}
 rect(0,H,w,h-H,grad(H,h,['#174768','#0b3047','#072637','#051327']));
 for(let i=0;i<340;i++){
  let f=rnd(i+113),x=rnd(1121+i)*w,y=H+(h-H)*f,z=(1+f*4)*u,k=sin(i+t*1.42);
  line(i%3?'#6fd7d42f':'#9ddadf20',(.6+.25*k+.65*f)*u,x,y,x+z*(1.7+k)*3,y)
 }
 // Faceted limestone headlands curve around a bright sheltered bay.
 for(let layer=0;layer<3;layer++){
  let a=[0,h*.62];for(let i=0;i<=30;i++){
   let x=i/30,y=.557+layer*.04+.016*sin(x*11+layer)+.011*sin(x*19)-.045*x*x-.012*rnd(330+i);
   a.push(x*w,y*h)
  }poly(['#225373','#193e60','#102e4b'][layer],...a,w,H,0,H)
 }
 line('#9cdbc1aa',u*.9,0,H,w,H);
 const houses=Math.min(100,Math.ceil(w/(9*u)));
 for(let j=0;j<2;j++)for(let i=0;i<houses;i++){
  const k=1705+i+j*houses,x=(i+.25*rnd(k))*w/houses,r=(4+4*rnd(k+142))*u,b=H-j*13*u-(1-j)*2*u-6*u*rnd(k+87),y=b-r*(.7+rnd(k+193)),lit=ease((p-.12-.42*abs(x-X)/w-.09*rnd(k+917))/.1);
  const on=lit>.01,wall=j?'#21536a':'#214663';
  rect(x-r,y,r*2,b-y,wall);
  poly(j?'#142e4a':'#152e43',x-r*1.2,y,x-r*.25,y-r*.7,x+r*.62,y-r*.65,x+r*1.22,y);
  if(on){c.globalAlpha=lit;glow(x,y+3*u,13*u,'#ffae4160');rect(x-r*.54,y+u,Math.max(u,r*.4),2.3*u,i%3?'#ffe194':'#ffc85b');if(i%2)rect(x+r*.2,y+u,1.8*u,2.3*u,'#fff3c5');c.globalAlpha=1}
  if(!j&&on)for(let n=0;n<7;n++){
   let a=(n+.2*rnd(i))*u*2.8,xx=x+sin(n*3+i+t*1.5)*(2+n)*u;
   c.globalAlpha=lit*(.52-n*.062);line('#ffce72',u,xx,H+a,xx+(2+n*.48)*u,H+a);c.globalAlpha=1
  }
 }
 // Sequenced bursts retain a fine scattering of embers at the greeting.
 function starburst(cx,cy,r,start,color,seed){
  const a=clip((p-start)/.33);if(a<=0)return;
  if(a<.24){let z=1-(1-a/.24)**2,yy=H+(cy-H)*z;line('#ffe1a990',u,cx,yy,cx,yy+12*u);glow(cx,yy,9*u,'#fff2bb');return}
  const b=(a-.24)/.76,f=1-(1-b)**3;
  if(b<.5)glow(cx,cy,r*.6,'#ffcd6720');
  for(let j=0;j<52;j++){
    const angle=j*T/52+seed,k=r*(.48+.52*rnd(j+seed)),z=(j%4?1:.55);
    const ray=v=>[cx+cos(angle)*k*v*z,cy+sin(angle)*k*v*z+b*b*k*.23*v];
    c.globalAlpha=(.84+.16*(1-b))*(.81+.18*sin(t*3+j));line(color,u*(j%2?1.35:1.9),...ray(f*(.47+.28*b)),...ray(f));
    c.globalAlpha=Math.min(1,c.globalAlpha*1.7);dot(...ray(f),u*(1.1+.85*rnd(j)),j%4?color:'#fffbd8');
    if(j%4===0)dot(...ray(f*.47),u,color)
  }c.globalAlpha=1
 }
 starburst(.63*w,.373*h,Math.min(.182*w,.129*h),.43,'#ffd778',13);
 starburst(.86*w,.48*h,Math.min(.124*w,.098*h),.56,'#7cf9e4',78);
 starburst((Yside?.49:.13)*w,(Yside?.352:.345)*h,Math.min(.122*w,.093*h),.68,'#ffab83',268);
 if(p>.48)glow(.68*w,.74*h,100*u,'#f0c68019');
 // Beacon turning through haze.
 const lit=ease(p/.13),ang=-.035+.14*sin(p*9+.3),span=w-X;
 if(lit>0){
  c.save();c.translate(X,Y);c.rotate(ang);c.globalAlpha=lit;
  const g=c.createLinearGradient(0,0,span,0);g.addColorStop(0,'#fffdd9d0');g.addColorStop(.32,'#ffe8a84f');g.addColorStop(1,'#fffab100');
  poly(g,0,-4*u,span*1.2,-span*.12,span*1.2,span*.12,0,4*u);
  poly('#fffce51c',0,-3*u,span,-span*.045,span,span*.045,0,3*u);
  c.restore()
 }
 // Painted lighthouse, gallery, railings and lantern room.
 c.save();c.translate(X,Y);c.scale(u,u);
 let foot=(H-Y)/u+20;
 poly('#d6d7bf',-14,20,14,20,29,foot,-29,foot);
 poly('#718ca4',-14,20,-4,20,-8,foot,-29,foot);
 poly('#ffebbb',10,20,14,20,29,foot,19,foot);
 for(let j=0;j<2;j++){
   const y=34+j*foot*.35,k=foot*.145,L=14+15*(y-20)/(foot-20),R=L+15*k/(foot-20);
   poly('#b14b43',-L,y,L,y,R,y+k,-R,y+k);poly('#6f3d51',-L,y,-5,y,-7,y+k,-R,y+k)
 }
 for(let j=0;j<3;j++){let y=foot*(.33+.22*j);rect(2,y,5,11,'#203449');if(lit>.1)rect(3,y+1,3,8,'#ffcd80')}
 rect(-21,15,42,6,'#0a2139');rect(-23,13,46,2,'#f0cf9d');
 for(let j=-3;j<=3;j++)line('#092039',1.4,j*7,3,j*7,14);
 line('#092039',1.4,-21,4,21,4);rect(-14,-13,28,26,'#102d43');
 rect(-11,-10,22,20,lit>.45?'#ffd585':'#84d1cd');
 for(let j=-1;j<=1;j++)line('#163449',1,j*8,-11,j*8,11);
 poly('#092039',-19,-13,-11,-21,0,-26,11,-21,19,-13);line('#f7b978',1.8,-18,-13,18,-13);
 line('#092039',2,0,-24,0,-35);dot(0,-35,2.5,'#ffca7c');
 glow(0,0,38+lit*46,lit>.3?'#ffcf6faf':'#9aefe969');
 dot(0,0,4+lit*4,'#fff8d0');
 if(!p){c.strokeStyle='#ffe2a0';c.globalAlpha=.65+.2*sin(t*2);c.lineWidth=1.5;c.beginPath();c.arc(0,0,30+3*sin(t*2),0,T);c.stroke()}
 c.restore();
 // The point, sea foam and broken coral.
 const shore=[0,H-22*u,X-52*u,H+4*u,X+28*u,H+5*u,X+65*u,H+31*u,X+45*u,H+49*u,X+96*u,H+82*u,X+22*u,h,0,h];
 poly('#091b2a',...shore);poly('#2a5455',...shore.slice(0,8),X+12*u,H+26*u,0,H+50*u);
 poly('#497573',0,H-25*u,X-44*u,H+2*u,X+28*u,H+3*u,X+40*u,H+13*u,0,H+6*u);
 // A small keeper's cottage, its shutters lighting after the beacon.
 c.save();c.translate(X-57*u,H+5*u);c.scale(u,u);
 rect(-25,-22,47,22,'#91aaad');rect(-25,-22,17,22,'#546d7d');
 poly('#7e3e45',-29,-21,-15,-34,15,-34,27,-21);poly('#b55143',-15,-34,15,-34,27,-21,-6,-21);
 rect(-1,-15,7,15,'#153846');rect(11,-14,7,8,lit>.6?'#ffd781':'#274555');
 rect(-20,-15,7,9,lit>.6?'#ffdb81':'#254151');
 line('#355062',1.1,-16,-15,-16,-6);c.restore();
 for(let j=0;j<35;j++){
  const a=rnd(j+420),x=(X+49*u)*a,y=H+u*(24+51*rnd(j+57)+12*a);
  poly(j%3?'#102434':'#183442',x,y,x+u*12,y-u*7,x+u*25,y-4*u,x+u*10,y+6*u);
 }
 for(let j=0;j<23;j++){
  let v=j/23,xx=X+(46+42*sin(v*3)+12*sin(j))*u,yy=H+u*(35+v*106);
  line('#68c7ba8c',u*(1.2+.55*sin(j+t)),xx,yy,xx+(10+6*sin(j))*u,yy-1.5*u)
 }
 c.restore();return {x:X,y:Y,r:Math.max(30,34*u)}
}
