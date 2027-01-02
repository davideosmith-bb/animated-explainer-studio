function sample(pct,mobile){
   const f=pct/100;
   return {label:pct+'% of the track',summary:'Turns so far · Large '+f.toFixed(2)+' · Small '+(2*f).toFixed(2),svg:frame(inverse(f),mobile)};
 }
