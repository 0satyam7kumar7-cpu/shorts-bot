// "Can a bed fly?" style: one continuous scene where each step shows a problem, adds a part and tests it.
let CLIP=null;
const SHOTS=SPEC.shots, TOTAL=SHOTS.reduce((a,s)=>a+s.d,0), VARIANT=0;
const START=SHOTS.map((s,i)=>SHOTS.slice(0,i).reduce((a,x)=>a+x.d,0));
const ADDED={}; SHOTS.forEach((s,i)=>{if(s.add)ADDED[s.add]=i});
const SPEED={ride:3,paddle:2.2,go:3,steer:2.2,wobble:1.6,cruise:2.8,fly:4,land:2,rise:1.5};
const TONE={red:'#e5383b',green:'#1fae5b',white:'#3a2f6b',gold:'#e8920c'};
const travelled=(n,t)=>SHOTS.slice(0,n).reduce((a,s)=>a+(SPEED[s.act]||0)*s.d,0)+(SPEED[SHOTS[n].act]||0)*t;
const bar=(a,b,r,color)=>{const d=sub(b,a),len=Math.hypot(...d),flat=Math.hypot(d[0],d[2]);add(cyl(r,r,len),color,[(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2],[Math.atan2(flat,d[1]),Math.atan2(d[0],d[2]),0])};
const wrap=(x,span)=>((x+span/2)%span+span)%span-span/2;
function world(dist,time,place,night){
  SKY=night?[.08,.1,.24]:place==='snow'?[.66,.8,.95]:[.55,.78,.98];
  const water=place==='river';
  if(water){box(120,.5,60,'#2f8fd0',[0,-.3,18],[0,0,0],{round:.05});box(120,.7,30,'#c9a36b',[0,-.15,-21],[0,0,0],{round:.05});box(120,.72,22,'#7fbf57',[0,-.13,-27],[0,0,0],{round:.05})}
  else box(120,.5,90,place==='snow'?'#eef4fb':'#7fbf57',[0,-.3,0],[0,0,0],{round:.05});
  if(place==='road'){box(120,.05,7,'#545a66',[0,-.03,0]);for(let i=0;i<20;i++)box(1.4,.02,.16,'#f4f6fb',[wrap(i*3.2-dist,64),0,2.4],[0,0,0],{flat:true})}
  else for(let i=0;i<60;i++){const x=wrap(rnd(i)*60-dist,60),z=-5+rnd(i+9)*16;if(Math.abs(z)<1.8&&Math.abs(x)<5)continue;
    if(water)box(.5+rnd(i+2),.02,.07,'#bfe6ff',[x+Math.sin(time*2+i)*.25,-.035,z],[0,0,0],{flat:true});
    else add(cyl(.01,.08,.25),place==='snow'?'#cfe0f2':'#4fa33c',[x,.05,z])}
  for(let i=0;i<7;i++){const x=wrap(i*11-dist*.8,77),z=-12-rnd(i)*4;add(cyl(1.7,1.7,1.9),'#d9a066',[x,1,z]);add(cyl(.05,2.4,1.7),place==='snow'?'#f7faff':'#b8862f',[x,2.8,z]);box(.7,1.1,.1,'#6b4226',[x,.75,z+1.7])}
  for(let i=0;i<22;i++){const x=wrap(i*4.3+rnd(i)*3-dist*.7,95),z=-15-rnd(i+5)*9;add(cyl(.22,.3,1.8),'#7a4f2a',[x,1,z]);for(const [dx,dy,r] of [[0,2.6,1.2],[-.8,2.1,.8],[.8,2.2,.85]])add(sphere(r),place==='snow'?'#dbe9f5':['#3f9d4f','#4fae55','#2f8a45'][i%3],[x+dx,dy,z])}
  for(let i=0;i<5;i++)cloud(wrap(i*13+time*.5-dist*.1,65),10+rnd(i)*4,-24);
  for(let i=0;i<4;i++){const x=wrap(i*9+time*2.5,36),y=7+Math.sin(time*3+i)*.3+i*.4;for(const s of [-1,1])box(.5,.05,.18,'#ffffff',[x+s*.24,y,-9],[0,0,s*Math.sin(time*9+i)*.6],{flat:true})}
  if(night){for(let i=0;i<50;i++)add(sphere(.05+rnd(i)*.04),'#ffffff',[rnd(i+3)*40-20,6+rnd(i+7)*10,-23],[0,0,0],{flat:true,glow:1})}}
function bikeWheel(x,spin){for(let i=0;i<26;i++){const q=i/26*6.283;add(sphere(.11),'#1d1f27',[x+Math.cos(q)*.85,.85+Math.sin(q)*.85,0])}
  for(let i=0;i<6;i++)box(1.68,.035,.035,'#b9c2cc',[x,.85,0],[0,0,spin+i*.524],{flat:true});add(cyl(.12,.12,.3),'#8a93a5',[x,.85,0],[Math.PI/2,0,0])}
function face(x,y,level){add(sphere(.44),'#c98a62',[x,y,0]);add(sphere(.45),'#1f1a20',[x-.07,y+.15,0]);for(const s of [-1,1])box(.05,.09,.09,'#1d1a26',[x+.42,y+.04,s*.16],[0,0,0],{flat:true});box(.06,.04+level*.14,.2,'#7a2430',[x+.42,y-.2,0],[0,0,0],{flat:true})}
function sitter(x,y,level){bar([x,y,0],[x+.1,y+1.05,0],.34,'#f4a100');face(x+.15,y+1.6,level);
  for(const s of [-1,1]){bar([x,y,s*.22],[x+.9,y+.05,s*.3],.16,'#2d4a7a');bar([x+.9,y+.05,s*.3],[x+1.05,y-.65,s*.3],.13,'#2d4a7a');box(.4,.15,.22,'#f4f6fb',[x+1.15,y-.7,s*.3]);
    bar([x,y+.95,s*.4],[x+.5,y+.55,s*.5],.11,'#f4a100');bar([x+.5,y+.55,s*.5],[x+.95,y+.75,s*.35],.09,'#c98a62')}}
// each base: half length L, half width W, roof height, and how it is drawn
const BASES={
  cycle:{L:1.35,W:.2,top:4.55,draw(spin,level){bikeWheel(-1.35,spin);bikeWheel(1.35,spin);
    for(const [a,b] of [[[-1.35,.85,0],[-.1,.8,0]],[[-.1,.8,0],[-.55,1.85,0]],[[-.55,1.85,0],[-1.35,.85,0]],[[-.55,1.75,0],[.95,1.85,0]],[[-.1,.8,0],[.95,1.85,0]],[[1.35,.85,0],[.88,2.3,0]]])bar(a,b,.075,'#e4572e');
    box(.55,.14,.32,'#2b2430',[-.6,1.98,0]);bar([.88,2.3,-.5],[.88,2.3,.5],.055,'#2b2430');
    const hip=[-.55,2.15,0];
    for(const s of [-1,1]){const q=-spin+(s>0?0:Math.PI),foot=[-.1+Math.cos(q)*.34,.8+Math.sin(q)*.34,s*.34],knee=[(hip[0]+foot[0])/2+.55,(hip[1]+foot[1])/2+.2,s*.3];
      bar([hip[0],hip[1],s*.2],knee,.15,'#2d4a7a');bar(knee,foot,.12,'#2d4a7a');box(.4,.14,.22,'#f4f6fb',[foot[0]+.08,foot[1],foot[2]]);box(.3,.07,.3,'#3b4050',[foot[0],foot[1]-.1,foot[2]])}
    bar([-.55,2.15,0],[-.1,3.2,0],.34,'#f4a100');
    for(const s of [-1,1]){bar([-.12,3.1,s*.4],[.35,2.65,s*.5],.11,'#f4a100');bar([.35,2.65,s*.5],[.86,2.33,s*.48],.09,'#c98a62')}
    face(.05,3.75,level)}},
  bed:{L:2.1,W:1.05,top:4.3,draw(spin,level){box(4.2,.35,2.1,'#8a5a35',[0,.75,0]);for(const x of [-1.9,1.9])for(const z of [-.9,.9])box(.25,.6,.25,'#5e3b22',[x,.35,z]);
    box(4,.4,1.95,'#f4f6fb',[0,1.12,0]);box(2.2,.12,2,'#e5383b',[.7,1.36,0]);box(.3,1.5,2.1,'#8a5a35',[-2.15,1.4,0]);box(.6,.25,1.3,'#8fd0ff',[-1.6,1.45,0]);sitter(-.7,1.65,level)}},
  bathtub:{L:1.8,W:.95,top:4.2,draw(spin,level){box(3.4,.3,1.8,'#f4f6fb',[0,.4,0]);for(const z of [-.85,.85])box(3.6,1.05,.2,'#f4f6fb',[0,.9,z]);for(const x of [-1.7,1.7])box(.22,1.05,1.9,'#f4f6fb',[x,.9,0]);
    for(const z of [-.95,.95])box(3.8,.14,.14,'#c9d1dc',[0,1.45,z]);bar([1.75,1.4,0],[1.75,1.9,0],.07,'#8a93a5');bar([1.75,1.9,0],[1.35,1.8,0],.07,'#8a93a5');sitter(-.7,1.05,level)}},
  sofa:{L:1.6,W:1.15,top:4.5,draw(spin,level){box(2.4,.55,2.3,'#7b4fc4',[0,.75,0]);box(.55,1.7,2.3,'#6a3fb0',[-1.2,1.5,0]);for(const z of [-1.15,1.15])box(2.6,1,.4,'#6a3fb0',[0,1.15,z]);
    for(const x of [-1.05,1.05])for(const z of [-1,1])box(.2,.45,.2,'#3b2a20',[x,.25,z]);box(1.9,.22,1.85,'#9a72dc',[.2,1.12,0]);sitter(-.55,1.45,level)}},
  chair:{L:.9,W:.75,top:4.4,draw(spin,level){box(1.4,.18,1.4,'#c98a3d',[0,1.15,0]);for(const x of [-.6,.6])for(const z of [-.6,.6])bar([x,0,z],[x,1.15,z],.09,'#8a5a35');
    for(const z of [-.6,.6])bar([-.65,1.1,z],[-.75,2.9,z],.09,'#8a5a35');box(.14,.7,1.35,'#c98a3d',[-.73,2.4,0]);sitter(-.35,1.45,level)}},
  cart:{L:1.6,W:.95,top:4.3,draw(spin,level){box(3.2,.18,1.9,'#b8752f',[0,.55,0]);for(const z of [-.9,.9])for(const y of [.85,1.2])box(3.2,.24,.12,'#d99a4a',[0,y,z]);for(const x of [-1.55,1.55])for(const y of [.85,1.2])box(.12,.24,1.9,'#c9863a',[x,y,0]);
    box(.7,.5,1,'#8a5a35',[-.75,.9,0]);sitter(-.7,1.3,level)}}};
function disc(x,y,z,r,spin){for(let i=0;i<20;i++){const q=i/20*6.283;add(sphere(r*.2),'#1d1f27',[x+Math.cos(q)*r,y+Math.sin(q)*r,z])}
  add(cyl(r*.8,r*.8,.14),'#c9d1dc',[x,y,z],[Math.PI/2,0,0]);for(let i=0;i<3;i++)box(r*1.5,.09,.18,'#8a93a5',[x,y,z],[0,0,spin+i*1.047],{flat:true})}
function paddleWheel(x,y,z,r,spin){for(let i=0;i<8;i++){const q=spin+i*.785;box(r*.4,.07,.65,'#f2c14e',[x+Math.cos(q)*r,y+Math.sin(q)*r,z],[0,0,q])}}
const PARTS_LIB={
  floats(b,o){for(const s of [-1,1]){const z=s*(b.W+.8+o.wide*.75),len=b.L*2+1;add(cyl(.38,.38,len),'#2f6fd6',[0,.28,z],[0,0,Math.PI/2]);for(const x of [-len/2,len/2])add(sphere(.38),'#2f6fd6',[x,.28,z]);
      for(let i=0;i<4;i++)add(cyl(.4,.4,.14),'#f4f6fb',[-len*.3+i*len*.2,.28,z],[0,0,Math.PI/2]);bar([-b.L*.8,.85,s*b.W*.5],[-b.L*.75,.4,z],.06,'#8a93a5');bar([b.L*.8,.85,s*b.W*.5],[b.L*.75,.4,z],.06,'#8a93a5')}},
  paddles(b,o){if(o.base==='cycle')paddleWheel(-1.35,.85,0,1.08,o.spin);else for(const s of [-1,1]){paddleWheel(-.2,.85,s*(b.W+.35),.75,o.spin);bar([-.2,.85,s*b.W*.6],[-.2,.85,s*(b.W+.35)],.07,'#8a93a5')}},
  rudder(b,o){const x=-(b.L+1.5);joint([x,.45,0],[0,o.turn,0],()=>{box(1.3,1.25,.12,'#ffd23f',[-.6,0,0]);box(.14,1.3,.14,'#8a93a5',[0,.5,0])});bar([-b.L,.9,0],[x,.95,0],.07,'#8a93a5')},
  sail(b,o){const x=-b.L*.7,h=b.top+1.2;bar([x,.8,0],[x,h,0],.07,'#8a5a35');for(let i=0;i<9;i++){const w=2.3*(1-i/10);box(w,.3,.05,i%3===1?'#e5383b':'#f4f6fb',[x-w/2-.08,2.3+i*(h-2.4)/9,Math.sin(o.time*3+i*.3)*.06],[0,0,0],{flat:true})}},
  canopy(b){const x=b.L*.95,z=b.W+.45;for(const sx of [-x,x])for(const sz of [-z,z])bar([sx,.9,sz*.9],[sx*.95,b.top,sz],.055,'#c9d1dc');for(let i=0;i<7;i++)box(x*2/6.4,.14,z*2.4,i%2?'#f4f6fb':'#1fae5b',[-x+i*x/3,b.top+.05+Math.sin(i/6*3.14)*.22,0])},
  flag(b,o){const x=-(b.L+.45);bar([x,.8,0],[x,3.3,0],.04,'#8a5a35');for(let i=0;i<6;i++)box(.17,.55,.04,'#ff4fa3',[x-.12-i*.17,3+Math.sin(o.time*7+i*.8)*.09,0],[0,0,0],{flat:true})},
  wheels(b,o){const out=o.base==='cycle'?.75:b.W+.3,x=Math.max(.9,b.L*.75);for(const sx of [-x,x])for(const s of [-1,1]){disc(sx,.15,s*out,.55,o.spin);bar([sx,.15,s*out],[sx,.7,s*b.W*.5],.07,'#8a93a5')}},
  engine(b,o){const x=-(b.L+.35);box(.8,.75,.9,'#545a66',[x,1.05,0]);for(let i=0;i<4;i++)box(.82,.07,.94,'#c9d1dc',[x,.8+i*.17,0]);bar([x-.3,.8,.3],[x-.9,.75,.3],.09,'#8a93a5');
    if(o.moving)for(let i=0;i<8;i++){const k=(o.time*2+rnd(i))%1;add(sphere(.08+k*.2),'#d5dbe4',[x-1-k*1.8,.75+k*.6,.3+(rnd(i+4)-.5)*k],[0,0,0],{flat:true})}},
  propeller(b,o){const x=b.L+.75,y=1.35;bar([b.L*.7,1.1,0],[x,y,0],.1,'#8a93a5');add(sphere(.22),'#e5383b',[x+.1,y,0]);for(let i=0;i<3;i++){const q=o.time*(o.moving?17:3)+i*2.094;box(.08,1.5,.24,'#2b2430',[x+.05,y+Math.cos(q)*.75,Math.sin(q)*.75],[q,0,0])}},
  wings(b){for(const s of [-1,1]){const z=s*(b.W+2.3);box(1.5,.13,3.9,'#f4f6fb',[.1,1.05,z],[s*-.08,0,0]);box(1.55,.15,.5,'#e5383b',[.1,1.2,s*(b.W+4)],[s*-.08,0,0]);bar([.2,.6,s*b.W*.6],[.1,1.05,z],.05,'#8a93a5')}},
  tail(b){const x=-(b.L+1.3);bar([-b.L*.8,1,0],[x,1.25,0],.11,'#8a93a5');box(.8,.1,2.3,'#f4f6fb',[x,1.25,0]);box(.75,1.3,.1,'#e5383b',[x-.05,1.95,0])},
  balloons(b,o){const colors=['#e5383b','#ffd23f','#2f6fd6','#1fae5b','#ff4fa3','#8a4fd6'];for(let i=0;i<14;i++){const x=(rnd(i)-.5)*3.4,y=b.top+1+rnd(i+20)*1.8+Math.sin(o.time*1.6+i)*.1,z=(rnd(i+40)-.5)*2.4;add(sphere(.62),colors[i%6],[x,y,z]);bar([x*.2,1.5,(i%2?1:-1)*b.W*.8],[x,y-.55,z],.012,'#3b4050')}},
  skis(b){for(const s of [-1,1]){const z=s*(b.W+.25),len=b.L*2+1.3;box(len,.11,.42,'#e5383b',[0,-.02,z]);box(.6,.11,.42,'#e5383b',[len/2+.22,.14,z],[0,0,.55]);for(const x of [-b.L*.6,b.L*.6])bar([x,0,z],[x,.7,s*b.W*.5],.07,'#8a93a5')}},
  rocket(b,o){const x=-(b.L+.5);for(const s of [-1,1]){const z=s*(b.W+.25);add(cyl(.32,.32,1.7),'#f4f6fb',[x+.2,1,z],[0,0,Math.PI/2]);add(cyl(.02,.32,.55),'#e5383b',[x+1.3,1,z],[0,0,-Math.PI/2]);
      if(o.moving)for(let i=0;i<9;i++){const k=(o.time*3+rnd(i+s*9))%1;add(sphere(.26*(1-k)+.03),k<.4?'#fff6a8':'#ff7a1a',[x-.8-k*2,1+(rnd(i)-.5)*k*.7,z+(rnd(i+2)-.5)*k*.7],[0,0,0],{flat:true,glow:1})}}},
  headlights(b,o){for(const s of [-1,1]){const x=b.L+.2,z=s*(b.W*.6+.2);add(sphere(.24),'#fff6a8',[x,1,z],[0,0,0],{flat:true,glow:1});bar([b.L*.8,.9,z*.6],[x,1,z],.06,'#8a93a5');
      for(let i=1;i<6;i++)add(sphere(.04+i*.012),'#fff6a8',[x+i*.55,1-i*.14,z+(rnd(i)-.5)*i*.15],[0,0,0],{flat:true,glow:1})}}};
function scene(n,t,time){const s=SHOTS[n],place=SPEC.place,water=place==='river',b=BASES[SPEC.base],dist=travelled(n,t);
  const has=k=>k in ADDED&&ADDED[k]<=n, moving=!!SPEED[s.act];
  const spin=-(moving||s.act==='spin'?time*4.5:0), wideAt=ADDED.wide, wide=wideAt===undefined||n<wideAt?0:n>wideAt?1:ease(t/.9);
  let z=0,y=0,roll=0,yaw=0,turn=0,pitch=0,alt=altitude(n,t);
  if(water&&s.act==='bank'){z=-7.2;y=.2}
  else if(water&&s.act==='rollin'){const k=ease(t/(s.d*.8));z=-7.2*(1-k);y=.2*(1-k)-Math.max(0,k-.55)*1.4}
  else if(s.act==='sink')y=-.63-ease(t/s.d)*1.5;
  else if(s.act==='rise'&&water){const k=ease((t-.5)/1.1);y=-2.1*(1-k)+Math.sin(t*4)*.05}
  else if(s.act==='stuck'){turn=Math.sin(t*2)*.1;z=0;pitch=Math.sin(t*14)*.015}
  else if(s.act==='steer'){yaw=Math.sin(t/s.d*6.283)*.45;turn=-yaw}
  else if(s.act==='wobble'){roll=Math.sin(t*5)*.22;pitch=Math.sin(t*3.2)*.08}
  if(s.act==='rise'&&!water)pitch=.12*(1-ease(t/s.d));
  if(!water&&has('wheels')&&SPEC.base!=='cycle')y+=.4;
  if(!['bank','rollin','stuck'].includes(s.act))y+=Math.sin(time*2.2)*(water||alt>0?.07:.015);
  const level=s.levels[Math.min(s.levels.length-1,Math.floor(t*12))]||0;
  joint([0,-alt,0],[0,0,0],()=>world(dist,time,place,!!SPEC.night&&ADDED.headlights!==undefined&&n>=ADDED.headlights-1));
  joint([0,y,z],[roll,yaw,pitch],()=>{b.draw(spin,level);
    for(const name of Object.keys(PARTS_LIB)){if(!has(name))continue;const fresh=ADDED[name]===n,k=fresh?clamp((t-.15)/.8):1,q=1-Math.pow(1-k,3);
      joint([0,(1-q)*6,0],[0,(1-q)*1.5,0],()=>PARTS_LIB[name](b,{wide,spin,turn,time,moving,base:SPEC.base}));
      if(fresh&&k>=1&&t<1.5){const w=(t-.95)/.5;if(w>=0&&w<=1)for(let i=0;i<24;i++){const a=i/24*6.283;add(sphere(.13*(1-w)+.02),'#fff6a8',[Math.cos(a)*(1+w*2.6),1.3+Math.sin(a)*(1+w*1.6),b.W+.6],[0,0,0],{flat:true,glow:1})}}}
    if(s.arrows)for(const x of [-1.2,0,1.2])for(const side of [-1,1]){const k=(time*1.4+x)%1,zz=side*(b.W+1.5+wide*.75);box(.14,.6,.14,'#39e58c',[x,-.1+k*.9,zz],[0,0,0],{flat:true,glow:1});add(cyl(.02,.26,.36),'#39e58c',[x,.35+k*.9,zz],[0,0,0],{flat:true,glow:1})}});
  if(water&&(moving||s.act==='rise'||s.act==='sink'))for(let i=0;i<22;i++){const k=(time*1.8+rnd(i))%1,under=s.act==='sink'||s.act==='rise';add(sphere(.13*(1-k)+.03),'#e8f7ff',under?[(rnd(i+1)-.5)*3.6,.05+k*.9,(rnd(i+2)-.5)*2]:[-(b.L+.6)-k*3.2,.02+Math.sin(k*3.14)*.7,(rnd(i+2)-.5)*(1+k*2)],[0,0,0],{flat:true})}
  if(alt>2)for(let i=0;i<7;i++)cloud(wrap(i*9-dist*1.3,54),-1+rnd(i)*5-(i%2)*3,-8-rnd(i+2)*5);
  if(s.tone==='gold'&&!SPEC.night)add(sphere(1.4),'#ffd23f',[-7,9,-14],[0,0,0],{flat:true,glow:1});
  if(alt<.1)for(let i=0;i<34&&s.tone!=='white';i++){const a=i/34*6.283+time*.8;box(.45,.04,.16,TONE[s.tone]||'#ffffff',[Math.cos(a)*(b.L+2.3),.03,z+Math.sin(a)*(b.W+2.3)],[0,-a-1.57,0],{flat:true,glow:1})}}
function altitude(n,t){const s=SHOTS[n];if(SPEC.place==='river')return 0;
  const before=n?altitude(n-1,SHOTS[n-1].d):0;
  if(s.act==='rise'||s.act==='fly')return Math.max(before,0)+(8-before)*ease(t/(s.d*.9));
  if(s.act==='land')return before*(1-ease(t/(s.d*.9)));
  return before}
const ANGLE={front:[.25,13,3.6],side:[0,13.5,3],low:[.75,11.5,1.6],high:[-.55,14,7.5],back:[-1.05,13,4.2],close:[.5,9.5,3.4],far:[.1,19,6]};
function camera(n,t){const at=i=>ANGLE[SHOTS[i].cam]||ANGLE.side,now=at(n),before=n?at(n-1):ANGLE.far,k=ease(t/1.1),p=before.map((v,i)=>v+(now[i]-v)*k),a=p[0]+t*.035;
  const has=name=>ADDED[name]!==undefined&&n>=ADDED[name];
  if(has('canopy'))p[1]=Math.max(p[1],15.5);if(has('wings'))p[1]=Math.max(p[1],19);if(has('balloons')){p[1]=Math.max(p[1],19);}
  if(BASES[SPEC.base].L>1.5)p[1]*=1.12;
  const up=has('balloons')?1.6:0;
  const s=SHOTS[n],water=SPEC.place==='river',z=water&&s.act==='bank'?-7.2:water&&s.act==='rollin'?-7.2*(1-ease(t/(s.d*.8))):0;return [[Math.sin(a)*p[1],p[2]+up,z+Math.cos(a)*p[1]],[0,1.9+up,z]]}
function wrapText(words,max){const rows=[[]];let w=0;for(const word of words){const m=ui.measureText(word).width+22;if(w+m>max&&w){rows.push([]);w=0}rows[rows.length-1].push(word);w+=m}return rows}
function captionLine(s,t){const all=s.caption.split(/\s+/),per=5,at=Math.min(all.length-1,Math.floor(clamp(t/(s.d*.92))*all.length)),start=Math.floor(at/per)*per;
  ui.font='900 66px sans-serif';ui.textAlign='left';ui.textBaseline='middle';ui.lineJoin='round';let k=start;const rows=wrapText(all.slice(start,start+per),960);
  rows.forEach((r,i)=>{let x=540-r.reduce((a,w)=>a+ui.measureText(w).width+22,-22)/2;const y=1500+i*88;for(const w of r){ui.lineWidth=16;ui.strokeStyle='#14101f';ui.strokeText(w,x,y);ui.fillStyle=k===at?'#ffd23f':s.who==='girl'?'#ff9ed2':'#fff';ui.fillText(w,x,y);x+=ui.measureText(w).width+22;k++}})}
function pill(text,y,size,color,k){if(k<=0||!text)return;ui.save();ui.font=`900 ${size}px sans-serif`;ui.textAlign='center';ui.textBaseline='middle';const w=Math.min(980,ui.measureText(text).width+size*1.2);
  ui.translate(540,y);ui.scale(k,k);ui.fillStyle=color;ui.strokeStyle='#14101f';ui.lineWidth=9;ui.beginPath();ui.roundRect(-w/2,-size*.85,w,size*1.7,size*.4);ui.fill();ui.stroke();ui.fillStyle='#fff';ui.fillText(text,0,4,w-40);ui.restore()}
function frameAt(time){let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n];items=[];scene(n,t,time);const [cam,look]=camera(n,t);render(cam,look,.74);ui.drawImage(glc,0,0);
  const v=ui.createRadialGradient(540,900,560,540,960,1300);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(10,15,40,.4)');ui.fillStyle=v;ui.fillRect(0,0,1080,1920);
  if(SPEC.headline)pill(SPEC.headline,150,46,'#3a2f6b',1);
  pill(s.label,310,70,TONE[s.tone]||TONE.white,pop(t*3));
  pill(s.info,430,40,'#14101f',pop(Math.max(0,t-.6)*3));
  captionLine(s,t);ui.font='700 28px sans-serif';ui.textAlign='center';ui.fillStyle='rgba(255,255,255,.85)';ui.fillText("ANIMATION ONLY - DON'T TRY THIS",540,1800);
  ui.fillStyle='#ffd23f';ui.fillRect(0,0,1080*time/TOTAL,12)}
