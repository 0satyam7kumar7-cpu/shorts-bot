// Prop library. Add new objects here; scenes combine them.
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const ease=v=>{v=clamp(v);return v*v*(3-2*v)};
const pop=v=>{v=clamp(v);return 1+2.7*Math.pow(v-1,3)+1.7*Math.pow(v-1,2)};   // overshoot
const mix=(a,b,k)=>a.map((v,i)=>v+(b[i]-v)*k);

let THEME=['#6fa8d6','#dcebd3','#d9b98a'];
function workshop(){
  box(16,.5,9,THEME[0],[0,-.25,0],[0,0,0],{grid:true,round:.05});
  box(16.4,.35,.5,'#c98a4b',[0,-.2,4.6]);
  box(30,18,.4,THEME[1],[0,5,-5.2],[0,0,0],{round:.05});
  box(9,4.6,.2,THEME[2],[0,3.6,-4.9]);
  for(let i=-8;i<=8;i++)for(let j=0;j<7;j++)add(cyl(.05,.05,.04),'#8a6a45',[i*.5,1.8+j*.55,-4.78],[Math.PI/2,0,0],{flat:true});
  // tools
  for(const [x,c] of [[-3.4,'#e4573d'],[-2.6,'#f2b33d'],[2.9,'#3d8fe4']]){box(.22,1.1,.18,c,[x,3.9,-4.65]);box(.1,.9,.1,'#b9c2cc',[x,2.95,-4.65])}
  box(2.4,.14,.6,'#c98a4b',[2.3,4.9,-4.6]);
  [['#ef6f91',1.6],['#f4d35e',2.3],['#57b894',3.0]].forEach(([c,x])=>box(.5,.6,.4,c,[x,5.27,-4.6]));
}
function fan(x,y,z,spin){add(cyl(.62,.62,.14),'#2b2f3a',[x,y,z]);
  for(let i=0;i<7;i++){const a=spin+i/7*Math.PI*2;box(.46,.05,.17,'#59606f',[x+Math.cos(a)*.3,y+.1,z-Math.sin(a)*.3],[.35,a,0])}
  add(cyl(.15,.15,.2),'#c9d1dc',[x,y+.1,z])}
function gpuCard(explode,spin){ // layers lift apart
  const e=ease(explode);
  box(4.6,.12,2.1,'#2f9e63',[0,.45,0]);                                    // circuit board
  for(let i=0;i<11;i++)box(.16,.1,.3,'#f2c14e',[-1.9+i*.2,.42,1.15]);
  box(.95,.16,.95,'#c9d1dc',[0,.59,0]);box(.66,.08,.66,'#7b5cff',[0,.7,0],[0,0,0],{glow:e*.8});
  for(const x of [-1.15,1.15])for(const z of [-.55,.05,.65])box(.55,.14,.38,'#23262f',[x,.58,z]);
  const y1=.85+e*1.25; box(4.4,.14,1.95,'#aeb8c6',[0,y1,0]);
  for(let i=0;i<22;i++)box(.07,.36,1.75,'#d5dce6',[-2+i*.19,y1+.22,0]);       // heatsink
  const y2=1.45+e*2.35; box(4.7,.3,2.2,'#eef1f6',[0,y2,0]);
  for(const x of [-1.5,0,1.5])fan(x,y2+.2,0,spin);
}
function robot(x,y,z,s,color,t,arms){ // little worker
  box(.7*s,.7*s,.55*s,color,[x,y+.65*s,z]);box(.85*s,.6*s,.65*s,'#f4f6fb',[x,y+1.38*s,z]);
  for(const d of [-.18,.18]){add(sphere(.085*s),'#23262f',[x+d*s,y+1.42*s,z+.34*s],[0,0,0],{flat:true});box(.2*s,.34*s,.25*s,'#3b4050',[x+d*s,y+.15*s,z])}
  const a=arms?Math.sin(t*9)*.7:0;for(const d of [-1,1])box(.16*s,.55*s,.18*s,color,[x+d*.48*s,y+.72*s,z+.1*s],[a*d,0,d*.35]);
}
function label(text,x,y,z,w,color,tilt=0){const tex=card('l'+text,512,160,(g,W,H)=>{g.fillStyle='#fff';g.font='bold 104px sans-serif';g.font='bold '+Math.min(120,104*460/g.measureText(text).width)+'px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(text,W/2,H/2+6)});
  box(w,w*.32,.14,color,[x,y,z],[tilt,0,0],{tex,round:.06})}
// picture painted on the big screen: 16 x 20 tiles
function paint(i,j){const dx=i-7.5,dy=j-12;if(Math.hypot(i-11.5,j-15)<2.3)return '#ffd23f';
  if(j<5+2*Math.sin(i*.6))return '#2f9e63';if(j<8+3*Math.cos(i*.45+1))return '#3f7d8c';return j>13?'#5b6ee1':j>10?'#c86bd1':'#ff8a5b'}
function screen(x,y,z,filled){ // filled(i,j) -> 0..1
  box(4.4,5.4,.3,'#23262f',[x,y,z]);box(.5,.8,.3,'#3b4050',[x,y-3,z]);box(2,.15,1,'#3b4050',[x,y-3.4,z]);
  for(let i=0;i<16;i++)for(let j=0;j<20;j++){const f=clamp(filled(i,j));
    box(.245,.245,.06,f>0?paint(i,j):'#39405a',[x-1.9+i*.2533,y-2.45+j*.2579,z+.17+(1-f)*(f>0?.8:0)],[0,0,0],{flat:true,round:.02,glow:f>0?.5:0})}
}
