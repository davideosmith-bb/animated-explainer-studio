
const data={"title": "Who pays the fare?", "scenes": [{"id": "fare", "title": "Who pays the fare?", "duration": 5, "description": "Illustrative example. The rider and a public fund split the cost of one journey.", "fare": 5, "rider": 3, "split_summary": {"total": "fare", "part": "rider", "labels": ["Fare", "Rider", "Public fund"], "unit": "$"}}]};
function frame(t,mobile=false){
 const row=data.scenes[0], {fare,rider}=row;
 if(!(Number.isFinite(fare)&&Number.isFinite(rider)&&rider>=0&&fare>=rider&&fare>0))throw Error('Check fare');
 const ratio=rider/fare, q=Math.min(1,t/(row.duration*.54)), progress=q*q*(3-2*q);
 const h=mobile?586:540,w=mobile?520:960,bar=w-96;
 const text=(x,y,txt,font=34)=>`<text x="${x}" y="${y}" font-family="DejaVu Sans" font-size="${font}" fill="#262039">${txt}</text>`;
 const money=n=>'$'+n.toFixed(2);
 return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><rect width="100%" height="100%" fill="#fff5dd"/>
 ${text(48,80,'ONE JOURNEY    /    EXAMPLE',mobile?24:22)}${text(48,180,'Fare   '+money(fare),mobile?48:68)}
 <rect x="48" y="240" width="${bar}" height="78" fill="#e3dac8"/>
 <rect x="${48+bar*ratio*(1-progress)}" y="240" width="${bar*ratio*progress}" height="78" fill="#205b68"/>
 <rect x="${48+bar*ratio}" y="240" width="${bar*(1-ratio)*progress}" height="78" fill="#d9693d"/>
 <rect x="48" y="388" width="30" height="30" fill="#205b68"/>${text(92,415,'Rider  '+money(rider))}
 <rect x="${mobile?48:494}" y="${mobile?480:388}" width="30" height="30" fill="#d9693d"/>${text(mobile?92:538,mobile?507:415,'Public fund  '+money(fare-rider),29)}</svg>`;
}
