// "Can a cycle become a boat?" style: one continuous scene where each step shows a problem, adds a part and tests it.
let CLIP=null;
const SHOTS=SPEC.shots, TOTAL=SHOTS.reduce((a,s)=>a+s.d,0), VARIANT=0;
const START=SHOTS.map((s,i)=>SHOTS.slice(0,i).reduce((a,x)=>a+x.d,0));
const ADDED={}; SHOTS.forEach((s,i)=>{if(s.add)ADDED[s.add]=i});
const SPEED={ride:3,paddle:2.2,steer:2.2,wobble:1.6,cruise:2.8};
const TONE={red:'#e5383b',green:'#1fae5b',white:'#3a2f6b',gold:'#e8920c'};
const travelled=(n,t)=>SHOTS.slice(0,n).reduce((a,s)=>a+(SPEED[s.act]||0)*s.d,0)+(SPEED[SHOTS[n].act]||0)*t;
const bar=(a,b,r,color)=>{const d=sub(b,a),len=Math.hypot(...d),flat=Math.hypot(d[0],d[2]);add(cyl(r,r,len),color,[(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2],[Math.atan2(flat,d[1]),Math.atan2(d[0],d[2]),0])};
const wrap=(x,span)=>((x+span/2)%span+span)%span-span/2;
function village(dist,time){SKY=[.55,.78,.98];
  box(120,.5,60,'#2f8fd0',[0,-.3,18],[0,0,0],{round:.05});                       // river
  box(120,.7,30,'#c9a36b',[0,-.15,-21],[0,0,0],{round:.05});box(120,.72,22,'#7fbf57',[0,-.13,-27],[0,0,0],{round:.05}); // bank and field
  for(let i=0;i<60;i++){const x=wrap(rnd(i)*60-dist,60),z=-5+rnd(i+9)*16;if(Math.abs(z)<1.6&&Math.abs(x)<5)continue;box(.5+rnd(i+2),.02,.07,'#bfe6ff',[x+Math.sin(time*2+i)*.25,-.035,z],[0,0,0],{flat:true})}
  for(let i=0;i<7;i++){const x=wrap(i*11-dist*.8,77),z=-12-rnd(i)*4;add(cyl(1.7,1.7,1.9),'#d9a066',[x,1,z]);add(cyl(.05,2.4,1.7),'#b8862f',[x,2.8,z]);box(.7,1.1,.1,'#6b4226',[x,.75,z+1.7])}
  for(let i=0;i<22;i++){const x=wrap(i*4.3+rnd(i)*3-dist*.7,95),z=-15-rnd(i+5)*9;add(cyl(.22,.3,1.8),'#7a4f2a',[x,1,z]);for(const [dx,dy,r] of [[0,2.6,1.2],[-.8,2.1,.8],[.8,2.2,.85]])add(sphere(r),['#3f9d4f','#4fae55','#2f8a45'][i%3],[x+dx,dy,z])}
  for(let i=0;i<9;i++){const x=wrap(i*7-dist,63);for(let k=0;k<5;k++)add(cyl(.02,.05,.8+rnd(i+k)*.5),'#3f9d4f',[x+k*.18,.55,-6.2-rnd(k)*.6],[0,0,(rnd(i*3+k)-.5)*.5])}
  for(let i=0;i<5;i++)cloud(wrap(i*13+time*.5-dist*.1,65),10+rnd(i)*4,-24);
  for(let i=0;i<4;i++){const x=wrap(i*9+time*2.5,36),y=7+Math.sin(time*3+i)*.3+i*.4;for(const s of [-1,1])box(.5,.05,.18,'#ffffff',[x+s*.24,y,-9],[0,0,s*Math.sin(time*9+i)*.6],{flat:true})}}
function bikeWheel(x,spin){for(let i=0;i<26;i++){const q=i/26*6.283;add(sphere(.11),'#1d1f27',[x+Math.cos(q)*.85,.85+Math.sin(q)*.85,0])}
  for(let i=0;i<6;i++)box(1.68,.035,.035,'#b9c2cc',[x,.85,0],[0,0,spin+i*.524],{flat:true});add(cyl(.12,.12,.3),'#8a93a5',[x,.85,0],[Math.PI/2,0,0])}
function cycleAndRider(spin,level){
  bikeWheel(-1.35,spin);bikeWheel(1.35,spin);
  for(const [a,b] of [[[-1.35,.85,0],[-.1,.8,0]],[[-.1,.8,0],[-.55,1.85,0]],[[-.55,1.85,0],[-1.35,.85,0]],[[-.55,1.75,0],[.95,1.85,0]],[[-.1,.8,0],[.95,1.85,0]],[[1.35,.85,0],[.88,2.3,0]]])bar(a,b,.075,'#e4572e');
  box(.55,.14,.32,'#2b2430',[-.6,1.98,0]);bar([.88,2.3,-.5],[.88,2.3,.5],.055,'#2b2430');
  const hip=[-.55,2.15,0];
  for(const s of [-1,1]){const q=spin*-1+(s>0?0:Math.PI),foot=[-.1+Math.cos(q)*.34,.8+Math.sin(q)*.34,s*.34],knee=[(hip[0]+foot[0])/2+.55,(hip[1]+foot[1])/2+.2,s*.3];
    bar([hip[0],hip[1],s*.2],knee,.15,'#2d4a7a');bar(knee,foot,.12,'#2d4a7a');box(.4,.14,.22,'#f4f6fb',[foot[0]+.08,foot[1],foot[2]]);box(.3,.07,.3,'#3b4050',[foot[0],foot[1]-.1,foot[2]])}
  bar([-.55,2.15,0],[-.1,3.2,0],.34,'#f4a100');
  for(const s of [-1,1]){bar([-.12,3.1,s*.4],[.35,2.65,s*.5],.11,'#f4a100');bar([.35,2.65,s*.5],[.86,2.33,s*.48],.09,'#c98a62')}
  add(sphere(.44),'#c98a62',[.05,3.75,0]);add(sphere(.45),'#1f1a20',[-.02,3.9,0]);for(const s of [-1,1])box(.05,.09,.09,'#1d1a26',[.47,3.79,s*.16],[0,0,0],{flat:true});box(.06,.04+level*.14,.2,'#7a2430',[.47,3.55,0],[0,0,0],{flat:true})}
const BOAT={ // each drawn in place; "wide" moves the floats further out
  floats(wide){for(const s of [-1,1]){const z=s*(1.05+wide*.85);add(cyl(.38,.38,3.6),'#2f6fd6',[0,.28,z],[0,0,Math.PI/2]);for(const x of [-1.8,1.8])add(sphere(.38),'#2f6fd6',[x,.28,z]);
      for(const x of [-1.1,-.4,.4,1.1])add(cyl(.4,.4,.14),'#f4f6fb',[x,.28,z],[0,0,Math.PI/2]);bar([-1.35,.85,0],[-1.2,.4,z],.06,'#8a93a5');bar([1.35,.85,0],[1.2,.4,z],.06,'#8a93a5')}},
  paddles(wide,spin){for(let i=0;i<8;i++){const q=spin+i*.785;box(.42,.07,.75,'#f2c14e',[-1.35+Math.cos(q)*1.08,.85+Math.sin(q)*1.08,0],[0,0,q])}},
  rudder(wide,spin,turn){joint([-2.45,.3,0],[0,turn,0],()=>{box(.9,.75,.08,'#e4572e',[-.4,-.1,0]);box(.1,.9,.1,'#8a93a5',[0,.35,0])});bar([-2.45,.75,0],[.8,2.2,.3],.03,'#23262f')},
  canopy(){for(const x of [-1.5,1.3])for(const z of [-.75,.75])bar([x,.9,z],[x*.95,4.5,z],.055,'#c9d1dc');for(let i=0;i<7;i++)box(.5,.14,2.1,i%2?'#f4f6fb':'#1fae5b',[-1.55+i*.5,4.55+Math.sin(i/6*3.14)*.22,0])},
  flag(wide,spin,turn,time){bar([-1.9,.8,0],[-1.9,3.3,0],.04,'#8a5a35');for(let i=0;i<6;i++)box(.17,.55,.04,'#ff4fa3',[-2.02-i*.17,3+Math.sin(time*7+i*.8)*.09,0],[0,0,0],{flat:true})}};
function scene(n,t,time){const s=SHOTS[n],dist=travelled(n,t);village(dist,time);
  const has=k=>k in ADDED&&ADDED[k]<=n, riding=SPEED[s.act]||s.act==='spin'||s.act==='sink';
  const spin=-(riding?time*4.5:0), wideAt=ADDED.wide, wide=wideAt===undefined||n<wideAt?0:n>wideAt?1:ease(t/.9);
  let z=0,y=0,roll=0,yaw=0,turn=0;
  if(s.act==='bank'){z=-7.2;y=.2}
  else if(s.act==='rollin'){const k=ease(t/(s.d*.8));z=-7.2*(1-k);y=.2*(1-k)-Math.max(0,k-.55)*1.4}
  else if(s.act==='sink')y=-.63-ease(t/s.d)*1.5;
  else if(s.act==='rise'){const k=ease((t-.5)/1.1);y=-2.1*(1-k)+Math.sin(t*4)*.05}
  else if(s.act==='stuck')turn=Math.sin(t*2)*.1;
  else if(s.act==='steer'){yaw=Math.sin(t/s.d*6.283)*.45;turn=-yaw}
  else if(s.act==='wobble')roll=Math.sin(t*5)*.22;
  if(s.act!=='bank'&&s.act!=='rollin')y+=Math.sin(time*2.2)*.05;
  const level=s.levels[Math.min(s.levels.length-1,Math.floor(t*12))]||0;
  joint([0,y,z],[roll,yaw,0],()=>{cycleAndRider(spin,level);
    for(const name of Object.keys(BOAT)){if(!has(name))continue;const fresh=ADDED[name]===n,k=fresh?clamp((t-.15)/.8):1,q=1-Math.pow(1-k,3);
      const from=items.length;joint([0,(1-q)*6,0],[0,(1-q)*1.5,0],()=>BOAT[name](wide,spin,turn,time));
      if(fresh&&k>=1&&t<1.5){const w=(t-.95)/.5;if(w>=0&&w<=1)for(let i=0;i<24;i++){const a=i/24*6.283;add(sphere(.13*(1-w)+.02),'#fff6a8',[Math.cos(a)*(1+w*2.6),1+Math.sin(a)*(1+w*1.6),.6],[0,0,0],{flat:true,glow:1})}}}
    if(has('floats')&&s.tone==='green'&&s.arrows)for(const x of [-1.2,0,1.2])for(const side of [-1,1]){const rise=(time*1.4+x)%1,zz=side*(1.05+wide*.85);box(.14,.6,.14,'#39e58c',[x,-.2+rise*.9,zz+side*.55],[0,0,0],{flat:true,glow:1});add(cyl(.02,.26,.36),'#39e58c',[x,.25+rise*.9,zz+side*.55],[0,0,0],{flat:true,glow:1})}});
  if(riding||s.act==='rise')for(let i=0;i<22;i++){const k=(time*1.8+rnd(i))%1,behind=s.act==='sink'||s.act==='rise';add(sphere(.13*(1-k)+.03),'#e8f7ff',behind?[(rnd(i+1)-.5)*3.6,.05+k*.9,(rnd(i+2)-.5)*2]:[-1.9-k*3.2,.02+Math.sin(k*3.14)*.7,(rnd(i+2)-.5)*(1+k*2)],[0,0,0],{flat:true})}
  if(s.act==='shade'||s.tone==='gold')add(sphere(1.4),'#ffd23f',[-7,9,-14],[0,0,0],{flat:true,glow:1});
  for(let i=0;i<34&&s.tone!=='white';i++){const a=i/34*6.283+time*.8;box(.45,.04,.16,TONE[s.tone]||'#ffffff',[Math.cos(a)*3.7,.03,z+Math.sin(a)*2.7],[0,-a-1.57,0],{flat:true,glow:1})}}
const ANGLE={front:[.25,13,3.6],side:[0,13.5,3],low:[.75,11.5,1.6],high:[-.55,14,7.5],back:[-1.05,13,4.2],close:[.5,9.5,3.4],far:[.1,19,6]};
function camera(n,t){const at=i=>ANGLE[SHOTS[i].cam]||ANGLE.side,now=at(n),before=n?at(n-1):ANGLE.far,k=ease(t/1.1),p=before.map((v,i)=>v+(now[i]-v)*k),a=p[0]+t*.035;
  if(ADDED.canopy!==undefined&&n>=ADDED.canopy){p[1]=Math.max(p[1],15.5);p[2]=Math.max(p[2],3.4)}
  const s=SHOTS[n],z=s.act==='bank'?-7.2:s.act==='rollin'?-7.2*(1-ease(t/(s.d*.8))):0;return [[Math.sin(a)*p[1],p[2],z+Math.cos(a)*p[1]],[0,1.9,z]]}
function wrapText(words,max){const rows=[[]];let w=0;for(const word of words){const m=ui.measureText(word).width+22;if(w+m>max&&w){rows.push([]);w=0}rows[rows.length-1].push(word);w+=m}return rows}
function captionLine(s,t){const all=s.caption.split(/\s+/),per=5,at=Math.min(all.length-1,Math.floor(clamp(t/(s.d*.92))*all.length)),start=Math.floor(at/per)*per;
  ui.font='900 66px sans-serif';ui.textAlign='left';ui.textBaseline='middle';ui.lineJoin='round';let k=start;const rows=wrapText(all.slice(start,start+per),960);
  rows.forEach((r,i)=>{let x=540-r.reduce((a,w)=>a+ui.measureText(w).width+22,-22)/2;const y=1500+i*88;for(const w of r){ui.lineWidth=16;ui.strokeStyle='#14101f';ui.strokeText(w,x,y);ui.fillStyle=k===at?'#ffd23f':'#fff';ui.fillText(w,x,y);x+=ui.measureText(w).width+22;k++}})}
function pill(text,y,size,color,k){if(k<=0||!text)return;ui.save();ui.font=`900 ${size}px sans-serif`;ui.textAlign='center';ui.textBaseline='middle';const w=Math.min(980,ui.measureText(text).width+size*1.2);
  ui.translate(540,y);ui.scale(k,k);ui.fillStyle=color;ui.strokeStyle='#14101f';ui.lineWidth=9;ui.beginPath();ui.roundRect(-w/2,-size*.85,w,size*1.7,size*.4);ui.fill();ui.stroke();ui.fillStyle='#fff';ui.fillText(text,0,4,w-40);ui.restore()}
function frameAt(time){let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n];items=[];scene(n,t,time);const [cam,look]=camera(n,t);render(cam,look,.74);ui.drawImage(glc,0,0);
  const v=ui.createRadialGradient(540,900,560,540,960,1300);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(10,15,40,.4)');ui.fillStyle=v;ui.fillRect(0,0,1080,1920);
  if(SPEC.headline)pill(SPEC.headline,150,46,'#3a2f6b',1);
  pill(s.label,310,70,TONE[s.tone]||TONE.white,pop(t*3));
  captionLine(s,t);ui.font='700 28px sans-serif';ui.textAlign='center';ui.fillStyle='rgba(255,255,255,.85)';ui.fillText("ANIMATION ONLY - DON'T TRY THIS",540,1800);
  ui.fillStyle='#ffd23f';ui.fillRect(0,0,1080*time/TOTAL,12)}
