// Plays a plan: SPEC={variant, headline, shots:[{d,caption,env,camera,who,move,prop,prop2,action,label,label2,levels}]}
const THEMES=[['#6fa8d6','#dcebd3','#d9b98a'],['#8b7fd6','#e8e0f5','#c7b4e8'],['#4fb89a','#fbeed3','#e8c590'],['#e08b6d','#dff0f5','#a9cfe0']];
let CLIP=null; // a frame of real footage for the current moment
function footage(s,n,t,time){ // real clip full screen with a slow push-in, honestly marked as stock
  const z=1.04+.08*(t/s.d);ui.drawImage(CLIP,540-540*z,960-960*z,1080*z,1920*z);
  const v=ui.createLinearGradient(0,1100,0,1920);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.55)');ui.fillStyle=v;ui.fillRect(0,1100,1080,820);
  if(t<.14){ui.fillStyle=`rgba(255,255,255,${.6*(1-t/.14)})`;ui.fillRect(0,0,1080,1920)}
  ui.font='700 30px sans-serif';ui.textAlign='right';ui.textBaseline='middle';ui.fillStyle='rgba(255,255,255,.75)';ui.fillText('STOCK FOOTAGE',1045,1885);
  if(n===0&&SPEC.headline){ui.save();if(FORMAT!=='story')ui.translate(0,270);headline(SPEC.headline,t);ui.restore()}
  if(FORMAT==='story'&&n>0){if(s.label)burst(t,540,330);tags(s,t)}
  hud(n,t,s,time);caption(s,t);ui.fillStyle=LOOK.hi;ui.fillRect(0,0,1080*time/TOTAL,12)}
const VARIANT=SPEC.variant, SHOTS=SPEC.shots, TOTAL=SHOTS.reduce((a,s)=>a+s.d,0);
// each camera: [from, to, lookFrom, lookTo]
const CAMS={
 drone:[[6,19,24],[1.2,4,11.5],[0,0,-5],[0,2,0]],
 push:[[3,4.5,15],[-1,3.2,9.5],[0,2,0],[0,2.1,0]],
 orbit:[[9,4,7.5],[-7,4.6,8.5],[0,1.8,0],[0,1.8,0]],
 track:[[-5,3,11],[5,3,11],[-.4,1.9,0],[.4,1.9,0]],
 low:[[2.5,.9,10],[-1.5,1.4,8.5],[0,2.3,0],[0,2.4,0]],
 top:[[.1,15,6],[.1,7,10],[0,.5,0],[0,1.6,0]],
 pull:[[.5,3,7.5],[-3,7,15],[0,2.2,0],[0,1.6,-2]],
 crane:[[2,.8,10],[-1,8,12],[0,2,0],[0,1.8,0]],
 closeup:[[-2.2,3.1,6.8],[-.6,2.9,5.6],[-.5,2.5,.6],[-.3,2.5,.6]],
 dolly:[[0,3.2,16],[0,2.8,8],[0,2,0],[0,2.1,0]],
 spin:[[-10,5,4],[1.5,3.4,11],[0,1.8,0],[0,2,0]],
};
function object(name,t,s,x,z,size){const fn=PROPS[name]; if(!fn||act(name,t,s,x,z,size))return; const u=t/s.d;
  let y=0,ry=0,k=1,dx=0,a=clamp((t-.3)/Math.max(.8,s.d*.6));
  if(s.action==='drop'){const q=clamp(t/.55);y=(1-q*q)*7+(t>.55?Math.abs(Math.sin((t-.55)*9))*.5*Math.exp(-(t-.55)*5):0)}
  else if(s.action==='spin')ry=ease(u)*Math.PI*2;
  else if(s.action==='bounce')y=Math.abs(Math.sin(t*5))*.6;
  else if(s.action==='grow')k=.45+.75*ease(u);
  else if(s.action==='shake')dx=Math.sin(t*38)*.09;
  else if(s.action==='fly')y=ease(u)*1.6+Math.sin(t*3)*.15;
  k*=Math.max(.01,pop(t*2.6));
  place([x+dx,y,z],size*k,ry+Math.sin(t*1.3)*.12,()=>fn(t,a))}
function scene(s,t,n){
  (ENVS[s.env]||ENVS.city)(t);
  const level0=s.levels[Math.min(s.levels.length-1,Math.floor(t*12))]||0;
  if(FORMAT==='versus'&&SPEC.pair){ // the two rivals stand side by side; the one that scores jumps, the other shrinks
    SPEC.pair.forEach((name,i)=>{const key='ab'[i],x=i?1.55:-1.55,mine=s.point===key,other=s.point&&!mine;
      object(name,t,{...s,action:mine?'crash':n===0?(i?'slam':'roll'):other?'none':s.side===key?'heartbeat':'none'},x,.6,other?.5:s.side===key?.78:.66)});
    if(s.who)person(0,-3,{girl:s.who==='girl',action:s.move==='walk'||s.move==='run'?'talk':s.move,talk:level0,face:s.side==='a'?-.5:s.side==='b'?.5:0},t);return}
  if(FORMAT==='guess'){const r=FIRST('reveal');
    if(n<r){object('mystery',t,{...s,action:s.countdown?'heartbeat':n===0?'crash':'bounce'},.8,0,.75);
      if(s.who)person(-1.25,1.4,{girl:s.who==='girl',action:s.move,talk:level0,face:.35},t);return}
    if(n===r){shards(.3,2,0,t/.9);shock(.3,0,t/.6)}}
  if(FORMAT==='countdown'&&s.rank){const h=[0,1.3,.85,.5][Math.min(3,s.rank)],color=['','#f5c542','#c9d1dc','#d9935b'][Math.min(3,s.rank)];
    box(2.5,h,1.8,color,[.75,h/2,-.3]);label('#'+s.rank,.75,h/2,.62,1.3,color);
    const from=items.length;object(s.prop,t,s,.75,-.3,.62);for(let i=from;i<items.length;i++){const lift=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,h,0,1]);items[i].pm=items[i].pm?mul(lift,items[i].pm):lift}
    if(s.who)person(-1.35,1.5,{girl:s.who==='girl',action:s.move,talk:level0,face:.4},t);return}
  const has=!!s.who, two=s.prop2&&s.prop2!==s.prop&&PROPS[s.prop2], level=level0;
  if(has){let x=-1.05,z=1.4,face=.28;
    if(s.move==='walk'||s.move==='run'){const k=ease(t/(s.d*.6));x=-6+4.95*k;face=k<.95?1.3:.28}
    const move=(s.move==='walk'||s.move==='run')&&t>s.d*.6?'talk':s.move;
    person(x,z,{girl:s.who==='girl',action:move,talk:level,face},t)}
  if(s.prop){ if(two){object(s.prop,t,s,has?.3:-1.1,has?-1:0,.55);object(s.prop2,Math.max(0,t-.6),s,has?1.45:1.1,has?.6:0,t>.6?.5:0)}
    else object(s.prop,t,s,has?.95:0,0,has?.72:1)}
  for(let i=0;i<12;i++){const q=i*2.4+t*.5;box(.09,.09,.09,COLORS[i%5],[Math.cos(q)*4,1+((i*.7+t*.4)%4.5),Math.sin(q)*2-1],[t+i,t*2,0],{flat:true,glow:.6})}
}
function lines(words,max){const rows=[[]];let w=0;for(const word of words){const m=ui.measureText(word).width+22;if(w+m>max&&rows[rows.length-1].length){rows.push([]);w=0}rows[rows.length-1].push(word);w+=m}return rows}
function chunks(text){const words=text.split(/\s+/),out=[[]];for(const w of words){const c=out[out.length-1];c.push(w);if(c.length>=5||(c.length>=2&&/[,.!?;:]$/.test(w)))out.push([])}
  if(!out[out.length-1].length)out.pop();if(out.length>1&&out[out.length-1].length<2){const l=out.pop();out[out.length-1].push(...l)}return out}
function caption(s,t){ // natural phrases, each word lights up as it is spoken
  const all=chunks(s.caption),weight=w=>w.length+2,total=all.flat().reduce((a,w)=>a+weight(w),0),spoken=t/(s.d*.95)*total;
  let before=0,i=0;while(i<all.length-1&&spoken>before+all[i].reduce((a,w)=>a+weight(w),0)){before+=all[i].reduce((a,w)=>a+weight(w),0);i++}
  const words=all[i];let cur=0,acc=before;while(cur<words.length-1&&spoken>acc+weight(words[cur])){acc+=weight(words[cur]);cur++}
  ui.font='800 64px sans-serif';ui.textBaseline='middle';ui.textAlign='left';
  const rows=lines(words,860),age=t-before/total*s.d*.95,z=1+.08*Math.max(0,1-age*8),h=92;
  const width=Math.max(...rows.map(r=>r.reduce((a,w)=>a+ui.measureText(w).width+22,-22)));
  ui.save();ui.translate(540,1450);ui.scale(z,z);
  ui.fillStyle=LOOK.bar;ui.beginPath();ui.roundRect(-width/2-38,-rows.length*h/2-24,width+76,rows.length*h+48,34);ui.fill();
  let n=0;rows.forEach((r,y)=>{let x=-r.reduce((a,w)=>a+ui.measureText(w).width+22,-22)/2;const cy=(y-(rows.length-1)/2)*h;
    for(const w of r){const m=ui.measureText(w).width;
      if(n===cur){ui.fillStyle=LOOK.hi;ui.beginPath();ui.roundRect(x-10,cy-42,m+20,84,16);ui.fill();ui.fillStyle=LOOK.ink}else ui.fillStyle=n<cur?'#ffffff':'#b9b4cf';
      ui.fillText(w,x,cy+3);x+=m+22;n++}});ui.restore();
}
function headline(text,t){ui.font='900 92px sans-serif';ui.textAlign='center';ui.textBaseline='middle';const rows=lines(text.toUpperCase().split(/\s+/),900),k=pop(t*2.5);
  ui.save();ui.translate(540,330);ui.scale(k,k);ui.lineJoin='round';rows.slice(0,3).forEach((r,i)=>{const y=(i-(rows.length-1)/2)*108;ui.lineWidth=20;ui.strokeStyle='#17122b';ui.strokeText(r.join(' '),0,y);ui.fillStyle=i%2?'#ffd23f':'#fff';ui.fillText(r.join(' '),0,y)});ui.restore()}
function tags(s,t){ // key words as big flat stickers, always fully on screen
  const k=pop((t-.5)*3); if(k<=0||!s.label)return;
  const two=s.label2&&s.prop2, list=two?[[s.label,300,'#7b5cff'],[s.label2,780,'#e4573d']]:[[s.label,540,'#7b5cff']];
  ui.font='900 72px sans-serif';ui.textAlign='center';ui.textBaseline='middle';
  for(const [text,x,color] of list){const w=Math.min(two?440:900,ui.measureText(text).width+80);
    ui.save();ui.translate(x,330);ui.rotate(-.04);ui.scale(k,k);ui.lineWidth=10;ui.strokeStyle='#17122b';ui.fillStyle=color;
    ui.beginPath();ui.roundRect(-w/2,-62,w,124,30);ui.fill();ui.stroke();ui.fillStyle='#fff';ui.fillText(text,0,4,w-50);ui.restore()}
}
const WEATHER={snow:'snow',underwater:'bubbles',night:'glow',bedroom:'glow',park:'leaves',stage:'glow',desert:'dust',beach:'dust'};
const GRADE={night:'rgba(70,40,190,.12)',beach:'rgba(255,140,60,.10)',desert:'rgba(255,150,40,.10)',snow:'rgba(90,150,255,.08)',underwater:'rgba(0,130,200,.16)',stage:'rgba(150,40,220,.10)',space:'rgba(60,60,200,.10)'};
function weather(env,time){const kind=WEATHER[env];if(!kind)return;
  for(let i=0;i<70;i++){const sp=.3+rnd(i+1),up=kind==='bubbles'||kind==='glow',drift=Math.sin(time*2+i)*30;
    let y=((rnd(i+2)*1920+time*sp*(kind==='snow'?260:90)*(up?-1:1))%1920+1920)%1920,x=(rnd(i+3)*1080+drift+(kind==='dust'?time*200*sp:0))%1080;
    ui.beginPath();
    if(kind==='snow'){ui.fillStyle='rgba(255,255,255,.85)';ui.arc(x,y,3+rnd(i)*7,0,7);ui.fill()}
    else if(kind==='bubbles'){ui.strokeStyle='rgba(220,245,255,.7)';ui.lineWidth=3;ui.arc(x,y,5+rnd(i)*14,0,7);ui.stroke()}
    else if(kind==='leaves'){if(i<18){ui.fillStyle='rgba(255,170,60,.85)';ui.ellipse(x,y,13,7,time*3+i,0,7);ui.fill()}}
    else{ui.fillStyle=kind==='dust'?'rgba(255,240,200,.45)':`rgba(255,${200+i%55},160,${.25+.4*Math.abs(Math.sin(time*3+i))})`;ui.arc(x,y,2+rnd(i)*5,0,7);ui.fill()}}}
function burst(t,x,y){const k=(t-.5)/.55;if(k<0||k>1)return; // sparks as a word sticker lands
  ui.save();ui.lineCap='round';ui.lineWidth=12*(1-k)+2;
  for(let i=0;i<14;i++){const q=i/14*6.283,r=90+k*330;ui.strokeStyle=['#ffd23f','#ffffff','#ff4fa3'][i%3];ui.beginPath();ui.moveTo(x+Math.cos(q)*r,y+Math.sin(q)*r*.55);ui.lineTo(x+Math.cos(q)*(r+60*(1-k)),y+Math.sin(q)*(r+60*(1-k))*.55);ui.stroke()}ui.restore()}
function fireworks(t){for(let f=0;f<4;f++){const k=(t-.3-f*.45)/.9;if(k<0||k>1)continue;const x=220+rnd(f+31)*640,y=520+rnd(f+47)*380;
  for(let i=0;i<34;i++){const q=i*.185,r=k*(150+rnd(i)*170);ui.fillStyle=`hsla(${f*85+i*3},95%,62%,${1-k})`;ui.beginPath();ui.arc(x+Math.cos(q)*r,y+Math.sin(q)*r+k*k*120,10*(1-k)+3,0,7);ui.fill()}}}
function film(s,n,t){ // colour grade, dark edges, cinema bars on the opening shot, flash on each cut
  if(GRADE[s.env]){ui.fillStyle=GRADE[s.env];ui.fillRect(0,0,1080,1920)}
  const v=ui.createRadialGradient(540,900,520,540,960,1250);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(10,5,30,.45)');ui.fillStyle=v;ui.fillRect(0,0,1080,1920);
  if(n===0){const h=190*(1-ease(clamp((t-1.1)/.7)));ui.fillStyle='#000';ui.fillRect(0,0,1080,h);ui.fillRect(0,1920-h,1080,h)}
  else if(t<.14){ui.fillStyle=`rgba(255,255,255,${.6*(1-t/.14)})`;ui.fillRect(0,0,1080,1920)}}
function frameAt(time){
  let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n],k=s.camera==='drone'?1-Math.pow(1-Math.min(1,t/1.7),3):ease(t/s.d)*.7+t/s.d*.3,c=CAMS[s.camera]||CAMS.push;
  if(MECHS[s.mechanism]){ // a diagram replaces the 3D scene; it keeps running across neighbouring shots
    let since=t;for(let i=n-1;i>=0&&SHOTS[i].mechanism===s.mechanism;i--)since+=SHOTS[i].d;
    mechanism(s.mechanism,since);if(n>0)tags(s,t);caption(s,t);ui.fillStyle=LOOK.hi;ui.fillRect(0,0,1080*time/TOTAL,12);return}
  if(CLIP){footage(s,n,t,time);return}
  items=[];scene(s,t,n);
  const whip=n>0?Math.max(0,1-t/.25):0,look=mix(c[2],c[3],k),cam=mix(look,mix(c[0],c[1],k),1.36);cam[0]+=whip*whip*8;
  const hit=s.action==='drop'&&t>.55?Math.exp(-(t-.55)*9):0;cam[0]+=Math.sin(t*75)*hit*.35;cam[1]+=Math.cos(t*63)*hit*.3;
  render(cam,look,s.camera==='dolly'?.6+.3*k:.74);
  ui.filter=whip>.05?`blur(${whip*14}px)`:'none';ui.drawImage(glc,0,0);ui.filter='none';
  film(s,n,t);weather(s.env,time);
  if(n===SHOTS.length-1)fireworks(t);
  if(n===0&&SPEC.headline){ui.save();if(FORMAT!=='story')ui.translate(0,270);headline(SPEC.headline,t);ui.restore()}
  if(FORMAT==='story'&&n>0){if(s.label)burst(t,540,330);tags(s,t)}
  hud(n,t,s,time);
  caption(s,t);
  ui.fillStyle=LOOK.hi;ui.fillRect(0,0,1080*time/TOTAL,12);
}
