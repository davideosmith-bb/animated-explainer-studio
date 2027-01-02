function sample(a,mobile){
   const second=data.scenes[1],p=(a-second.from)/(second.to-second.from);
   // Analytic inverse of 3x² − 2x³ for the high scene's 2.8 second change.
   const u=.5-Math.sin(Math.asin(1-2*p)/3);
   const length=2/Math.tan(a*Math.PI/180);
   return {label:a.toFixed(1)+'°',summary:'Shadow length · '+length.toFixed(2)+' m',svg:frame(data.scenes[0].duration+2.8*u,mobile)};
 }
