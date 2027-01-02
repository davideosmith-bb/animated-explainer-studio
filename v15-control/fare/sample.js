function sample(value,mobile){
 const row=data.scenes[0],saved=row.rider;
 if(row.fare!==5)throw Error('Review this fare and its domain');
 try{
  row.rider=row.fare-value;
  return {label:'BBD $'+value.toFixed(2),summary:'Rider $'+row.rider.toFixed(2)+' · Public fund $'+value.toFixed(2)+' · Total $5.00',svg:frame(row.duration,mobile)};
 }finally{row.rider=saved}
}
