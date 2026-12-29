// Places, people and extra objects. Everything is built from code.
function joint(p,r,fn){const n=items.length;fn();const m=model(p,r);for(let i=n;i<items.length;i++)items[i].pm=items[i].pm?mul(m,items[i].pm):m}
const SKIN=['#f2b98c','#d99a6c','#f7cba4'];
function person(x,z,o,t){ // o: {girl, action, talk, face}
  const act=o.action||'talk', walking=act==='walk', run=act==='run';
  const sw=walking?Math.sin(t*7)*.6:run?Math.sin(t*11)*.9:0, hop=act==='jump'?Math.abs(Math.sin(t*5))*.9:(walking||run?Math.abs(Math.sin(t*7))*.1:Math.sin(t*2)*.02);
  const shirt=o.girl?LOOK.girl:LOOK.boy, skin=SKIN[o.girl?2:0];
  joint([x,hop,z],[0,o.face||0,0],()=>{
    for(const s of [-1,1])joint([s*.22,1.15,0],[s*sw,0,0],()=>{box(.3,1.05,.32,'#3b4a6b',[0,-.55,0]);box(.34,.2,.52,'#f4f6fb',[0,-1.07,.1])});
    box(.86,1.05,.5,shirt,[0,1.68,0]);
    for(const s of [-1,1]){let rx=-s*sw,rz=s*.18;
      if(act==='wave'&&s>0){rz=2.5+Math.sin(t*9)*.35;rx=0}
      if(act==='talk'){rx=-.5-Math.sin(t*4+s*1.7)*.45;rz=s*(.3+Math.sin(t*3+s)*.2)}
      if(act==='point'&&s>0){rx=-1.55;rz=.45}
      if(act==='think'&&s>0){rx=-2.3;rz=-.35}
      if(act==='cheer'||act==='jump'){rz=s*(2.5+Math.sin(t*8)*.2);rx=0}
      joint([s*.55,2.08,0],[rx,0,rz],()=>{box(.24,.55,.26,shirt,[0,-.22,0]);box(.2,.45,.22,skin,[0,-.66,0]);add(sphere(.15),skin,[0,-.95,0])})}
    joint([0,2.2,0],[act==='think'?-.12:Math.sin(t*3)*.04,Math.sin(t*1.6)*.15,0],()=>{
      box(1.02,.98,.9,skin,[0,.55,0],[0,0,0],{round:.36});
      box(1.12,.42,1,o.girl?'#5a3424':'#2b2430',[0,1.0,-.04],[0,0,0],{round:.2});
      if(o.girl){box(1.12,1,.3,'#5a3424',[0,.55,-.42]);for(const s of [-1,1])add(sphere(.2),'#f2b33d',[s*.56,.86,-.1])}
      else box(.8,.2,.3,'#2b2430',[.15,.98,.44],[0,0,.12]);
      if(FORMAT==='guess')for(const s of [-1,1]){box(.34,.28,.04,'#41f0ff',[s*.22,.63,.5],[0,0,0],{flat:true,glow:.5});box(.36,.05,.05,'#14062e',[s*.22,.78,.5],[0,0,0],{flat:true})}
      if(FORMAT==='versus'){box(1.16,.2,1.04,o.girl?'#2f6fd6':'#d1495b',[0,.92,0]);box(.2,.16,.1,'#ffffff',[0,.92,.53],[0,0,0],{flat:true})}
      if(FORMAT==='countdown'){box(1.1,.34,1,o.girl?'#f28c28':'#2f9e63',[0,1.22,0],[0,0,0],{round:.16});box(.8,.1,.5,'#241503',[0,1.08,.66])}
      const blink=(t%3.1)<.12?.02:.11;
      for(const s of [-1,1]){box(.15,blink,.06,'#1d1a26',[s*.22,.63,.46],[0,0,0],{flat:true,round:.05});
        box(.22,.06,.05,'#2b2430',[s*.22,act==='think'&&s>0?.86:.8,.46],[0,0,0],{flat:true})}
      box(.3,.05+(o.talk||0)*.2,.06,'#8a2f3c',[0,.29,.455],[0,0,0],{flat:true,round:.02})})})}

// ---------- places ----------
const rnd=i=>{const v=Math.sin(i*127.1+11.7)*43758.5453;return v-Math.floor(v)};
const ground=(c,o={})=>box(80,.5,80,c,[0,-.26,0],[0,0,0],{round:.05,...o});
function cloud(x,y,z){for(const [dx,dy,r] of [[0,0,1.1],[1,-.1,.8],[-1,-.15,.75],[.3,.5,.7]])add(sphere(r),'#ffffff',[x+dx,y+dy,z],[0,0,0],{flat:true,glow:.6})}
function pine(x,z,s){add(cyl(.18*s,.22*s,.8*s),'#8a5a35',[x,.4*s,z]);for(let i=0;i<3;i++)add(cyl(.02,(.95-i*.2)*s,.9*s),'#3f9d63',[x,(1.1+i*.55)*s,z])}
function building(x,z,w,h,c){box(w,h,w,c,[x,h/2,z],[0,0,0],{round:.08});box(w*.8,.25,w*.8,'#3b4050',[x,h+.1,z]);
  for(let j=0;j<Math.min(7,h/1.1);j++)for(let i=0;i<2;i++)box(w*.24,.5,.06,rnd(x*7+j*3+i)>.45?'#fff3a8':'#8fd3ff',[x-w*.2+i*w*.4,.9+j*1,z+w/2+.02],[0,0,0],{flat:true,glow:.5,round:.02})}
function vehicle(x,z,c,dir){box(1.7,.45,.85,c,[x,.5,z]);box(.95,.42,.8,c,[x-.1*dir,.92,z]);box(.8,.28,.84,'#cfeaff',[x-.1*dir,.94,z]);
  for(const a of [-.55,.55])add(cyl(.24,.24,.98),'#23262f',[x+a,.27,z],[Math.PI/2,0,0])}
const ENVS={
 city(t){SKY=[.58,.82,.98];ground('#9bd08a');box(80,.06,3.2,'#545b6e',[0,0,4.6]);
   for(let i=-12;i<12;i++)box(1,.02,.14,'#ffffff',[i*2.4,.05,4.6],[0,0,0],{flat:true});
   box(14,.08,5.4,'#d8d2c4',[0,.01,0]);
   const C=['#f4a261','#e76f7a','#6fa8d6','#b9a3e8','#7fcfb0','#f2d16b'];
   for(let i=0;i<22;i++){const x=(i%11-5)*3.3+rnd(i)*1.2,z=-7-Math.floor(i/11)*5-rnd(i+3)*2;building(x,z,2+rnd(i+9),3+rnd(i+5)*7,C[i%6])}
   for(const s of [-1,1])for(let i=0;i<3;i++)pine(s*(5.5+i*1.6),-2+i*1.7,.9+rnd(i)*.4);
   vehicle(((t*4)%40)-20,4,'#e4573d',1);vehicle(20-((t*5+13)%40),5.3,'#3d8fe4',-1);
   cloud(-9+t*.3,11,-12);cloud(8+t*.2,13,-15)},
 park(t){SKY=[.66,.88,.99];ground('#8fcf6f');box(3,.06,30,'#e8d3a2',[0,0,6]);
   for(let i=0;i<26;i++){const x=(rnd(i)-.5)*30,z=-4-rnd(i+40)*14;pine(x,z,1+rnd(i+2))}
   for(const [x,z] of [[-5,0],[5.4,-1],[-7,3]])pine(x,z,1.2);
   for(let i=0;i<50;i++){const x=(rnd(i+80)-.5)*16,z=(rnd(i+90)-.5)*12;if(Math.abs(x)>2.2)add(sphere(.11),['#ff6b8a','#ffd23f','#ffffff'][i%3],[x,.12,z])}
   for(let i=0;i<5;i++){const x=Math.sin(t*.7+i*2)*4,y=3+Math.sin(t*2+i)*.6+i*.4,w=Math.sin(t*14+i)*.7;for(const s of [-1,1])box(.34,.04,.2,'#ff9f43',[x+s*.15,y,-2],[0,0,s*w],{flat:true})}
   cloud(-7+t*.3,10,-14);cloud(9,12,-18)},
 stadium(t){SKY=[.16,.2,.42];ground('#4fae63');for(let i=-7;i<8;i+=2)box(1,.02,30,'#5cbd70',[i*1.4,0,0],[0,0,0],{flat:true});
   box(2.2,.03,9,'#d9b77a',[0,.02,0]);
   for(let r=0;r<4;r++){box(32,.7,1.2,r%2?'#c94f5f':'#e8e4f2',[0,.4+r*.75,-9-r*1.2]);
     for(let i=0;i<34;i++){const x=(i-16.5)*.9,j=Math.abs(Math.sin(t*5+i*1.3+r))*.25;add(sphere(.24),['#ffd23f','#ef6f91','#57b894','#8fd3ff','#ffffff'][(i+r*2)%5],[x,1.05+r*.75+j,-9-r*1.2])}}
   for(const x of [-11,11]){add(cyl(.18,.24,11),'#9aa4b2',[x,5.5,-11]);box(3,1.6,.4,'#fff8c8',[x,11.2,-11],[0,0,0],{glow:1})}},
 space(t){SKY=[.05,.05,.14];ground('#8d8aa3');
   for(let i=0;i<16;i++){const x=(rnd(i)-.5)*24,z=(rnd(i+7)-.5)*18-3;if(Math.hypot(x,z)>4)add(cyl(.5+rnd(i)*.8,.8+rnd(i)*.9,.25),'#76728f',[x,.05,z])}
   for(let i=0;i<170;i++)add(sphere(.05+rnd(i)*.05),'#ffffff',[(rnd(i+1)-.5)*60,1+rnd(i+2)*30,-22-rnd(i+3)*8],[0,0,0],{flat:true,glow:1});
   add(sphere(3),'#3d8fe4',[-7,10,-18]);for(let i=0;i<9;i++)add(sphere(.8),'#57b894',[-7+Math.cos(i*2.4+t*.2)*2.4,10+Math.sin(i*5)*2,-18+Math.abs(Math.sin(i*2.4+t*.2))*2.4]);
   add(sphere(1.4),'#f2a65a',[8,13,-20]);for(let i=0;i<30;i++){const q=i/30*Math.PI*2;add(sphere(.16),'#f7d9a8',[8+Math.cos(q)*2.4,13+Math.sin(q)*.6,-20+Math.sin(q)*2.4])}},
 lab(t){SKY=[.7,.84,.8];THEME=THEMES[VARIANT%THEMES.length];workshop()},
 classroom(t){SKY=[.93,.86,.74];ground('#c98a5a');box(40,16,.4,'#f6e7c8',[0,7,-6.5]);box(10,4.6,.3,'#8a5a35',[0,4.4,-6.2]);box(9.4,4,.1,'#2f6b4f',[0,4.4,-6]);
   for(let i=0;i<14;i++)box(.4+rnd(i)*1.4,.09,.05,'#eef7ee',[-3.6+(i%3)*2.8,5.6-Math.floor(i/3)*.6,-5.9],[0,0,0],{flat:true});
   for(const s of [-1,1]){box(2.4,3.4,.1,'#bfe6ff',[s*8,4.6,-6.2],[0,0,0],{glow:.5});box(2,.2,1,'#a86b3c',[s*5,1.6,1]);for(const d of [-.8,.8])box(.15,1.6,.15,'#6b4a2f',[s*5+d,.8,1]);
     for(let i=0;i<3;i++)box(.3,.9-i*.12,.7,['#e4573d','#3d8fe4','#57b894'][i],[s*5-.5+i*.34,2.15,1])}},
};
// ---------- more objects ----------
const B=(c,w,h,d,x,y,z,r,o)=>box(w,h,d,c,[x,y,z],r||[0,0,0],o), S=(c,r,x,y,z,o)=>add(sphere(r),c,[x,y,z],[0,0,0],o), C=(c,a,b,h,x,y,z,r,o)=>add(cyl(a,b,h),c,[x,y,z],r||[0,0,0],o);
function animal(c,t,big,long){const g=Math.sin(t*6)*.25;B(c,1.7*long,.9,.85,0,1.25*big,0);for(const [x,s] of [[-.65,1],[.65,-1],[-.45,-1],[.45,1]])B(c,.24,1.1*big,.24,x*long,.55*big,(x*s>0?.25:-.25),[0,0,g*s]);
  B(c,.45,.9*big,.45,.85*long,1.75*big,0,[0,0,-.5]);B(c,.9,.75,.75,1.2*long,2.25*big,0);for(const z of [-.2,.2]){S('#1d1a26',.08,1.67*long,2.38*big,z);B(c,.2,.45,.16,1*long,2.75*big,z)}
  S('#1d1a26',.14,1.68*long,2.12*big,0);B(c,.7,.16,.16,-1.1*long,1.65*big,0,[0,0,-.6+Math.sin(t*9)*.3])}
Object.assign(PROPS,{
 laptop(t,a){B('#c9d1dc',2.8,.18,1.9,0,.12,.3);for(let i=0;i<30;i++)B('#3b4050',.2,.05,.2,-1.1+(i%10)*.245,.24,.1+Math.floor(i/10)*.3);joint([0,.2,-.65],[-.15-(1-ease(a*2))*1.2,0,0],()=>{B('#c9d1dc',2.8,1.9,.14,0,.95,0);B('#23262f',2.55,1.65,.06,0,.95,.09);for(let i=0;i<6;i++){const k=clamp(a*3-i*.3);if(k>0)B(COLORS[i%5],(.6+rnd(i)*1.4)*k,.12,.05,-.4,1.55-i*.24,.14,null,{glow:.6})}})},
 tv(t,a){B('#23262f',3.2,2.1,.4,0,1.8,0);B(['#8fd3ff','#ffd23f','#ef6f91'][Math.floor(t*2)%3],2.8,1.7,.1,0,1.8,.2,null,{glow:.6});B('#8a6a45',2.4,.5,1,0,.3,0)},
 camera(t,a){B('#3b4050',2.4,1.5,1,0,1.2,0);C('#23262f',.62,.62,.7,0,1.2,.75,[Math.PI/2,0,0]);C('#8fd3ff',.4,.4,.1,0,1.2,1.13,[Math.PI/2,0,0],{glow:.4});B('#e4573d',.5,.25,.4,-.7,2.05,0);if(t%1.6<.15)S('#ffffff',.5,.85,2.1,.4,{glow:1})},
 mic(t,a){C('#3b4050',.7,.85,.2,0,.1,0);C('#9aa4b2',.1,.1,1.8,0,1.1,0);S('#c9d1dc',.55,0,2.4,0);C('#23262f',.57,.57,.14,0,2.4,0);for(let i=0;i<3;i++){const k=(t*1.5+i/3)%1;for(const s of [-1,1])B('#ffd23f',.1,.5+k*.6,.1,s*(.9+k),2.4,0,null,{glow:1,flat:true})}},
 moneybag(t,a){S('#c99b5b',1.15,0,1.1,0);C('#c99b5b',.55,.35,.5,0,2.3,0);B('#8a5a35',.9,.16,.9,0,2.1,0);label('₹',0,1.15,1.15,1,'#57b894');for(let i=0;i<10;i++){const k=(t*.8+rnd(i))%1;C('#f5c542',.22,.22,.08,(rnd(i+3)-.5)*3.4,3.8-k*3.6,(rnd(i+5)-.5)*1.5,[k*7,0,k*5])}},
 crown(t,a){const y=1.2+Math.sin(t*3)*.15;C('#f5c542',1.1,1,.7,0,y,0);for(let i=0;i<7;i++){const q=i/7*Math.PI*2+t;C('#f5c542',.02,.25,.8,Math.cos(q),y+.7,Math.sin(q));S(COLORS[i%5],.14,Math.cos(q),y+1.15,Math.sin(q),{glow:.5})}},
 medal(t,a){const s=Math.sin(t*3)*.25;joint([0,3.2,0],[0,0,s],()=>{for(const d of [-1,1])B('#e4573d',.3,1.7,.12,d*.35,-.75,0,[0,0,d*.45]);C('#f5c542',.95,.95,.22,0,-2.1,0,[Math.PI/2,0,0],{glow:.25});C('#ffe37a',.62,.62,.28,0,-2.1,0,[Math.PI/2,0,0]);label('1',0,-2.1,.2,.7,'#e0a92e')})},
 cricket(t,a){for(const x of [-.45,0,.45])C('#e8c98a',.09,.09,2.2,x,1.1,-.4);const hit=t%2>1;for(const x of [-.22,.22])B('#e8c98a',.45,.1,.1,x,2.28+(hit?Math.abs(Math.sin(t*5))*1.2:0),-.4,[0,0,hit?t*6:0]);const k=(t%2);S('#d64541',.28,k<1?2.5-k*2.5:-(k-1)*2,k<1?.9+Math.sin(k*3.1)*.8:.9+(k-1),k<1?1.6-k*2:-.4+(k-1))},
 dog(t,a){animal('#c98a4b',t,.8,.9)}, horse(t,a){animal('#8a5a35',t,1.15,1.1)},
 cat(t,a){animal('#f2a65a',t,.65,.75)},
 satellite(t,a){joint([0,2,0],[.3,t*.8,.2],()=>{B('#f5c542',.9,.9,.9,0,0,0);for(const s of [-1,1]){B('#c9d1dc',.6,.08,.08,s*.75,0,0);B('#3d5fe4',1.5,.9,.08,s*1.75,0,0,null,{glow:.25});for(let i=-1;i<2;i++)B('#c9d1dc',.04,.9,.1,s*1.75+i*.4,0,0)}C('#f4f6fb',.55,.1,.35,0,.75,0)})},
 planet(t,a){S('#f2a65a',1.25,0,1.8,0);for(let i=0;i<34;i++){const q=i/34*Math.PI*2+t;S(i%2?'#f7d9a8':'#b9a3e8',.17,Math.cos(q)*2,1.8+Math.sin(q)*.5,Math.sin(q)*2)}},
 drone(t,a){const y=2+Math.sin(t*3)*.25;B('#f4f6fb',1.1,.4,.8,0,y,0);S('#23262f',.22,0,y-.3,.35);for(const x of [-1,1])for(const z of [-1,1]){B('#3b4050',.9,.1,.1,x*.7,y,z*.5,[0,-x*z*.6,0]);C('#23262f',.12,.12,.3,x*1.05,y+.1,z*.75);B('#9aa4b2',1,.03,.12,x*1.05,y+.28,z*.75,[0,t*30,0])}},
 bus(t,a){const x=(1-ease(a))*-4;B('#e4573d',3.8,1.6,1.3,x,1.35,0);B('#f4f6fb',3.82,.18,1.32,x,.95,0);for(let i=0;i<5;i++)B('#cfeaff',.5,.55,1.34,x-1.45+i*.7,1.7,0);for(const d of [-1.2,1.2])C('#23262f',.42,.42,1.45,x+d,.45,0,[Math.PI/2,0,0])},
 airplane(t,a){joint([0,2+Math.sin(t*2)*.2,0],[0,-.35,Math.sin(t*1.5)*.12],()=>{C('#f4f6fb',.45,.45,3.2,0,0,0,[0,0,Math.PI/2]);S('#f4f6fb',.45,1.6,0,0);B('#3d8fe4',.9,.12,4,.1,-.05,0);B('#3d8fe4',.5,1,.12,-1.45,.6,0,[0,0,.35]);B('#3d8fe4',.5,.1,1.5,-1.45,0,0);for(let i=0;i<5;i++)S('#8fd3ff',.12,-.8+i*.45,.12,.44)})},
 house(t,a){const k=ease(a*1.6);B('#f6d9a8',2.6,1.8*k+.05,2,0,.9*k,0);joint([0,1.8*k+(1-k)*3,0],[0,0,0],()=>{for(const s of [-1,1])B('#d1495b',1.8,.22,2.3,s*.68,.48,0,[0,0,-s*.66])});B('#8a5a35',.6,1,.1,0,.5,1.02);for(const s of [-.8,.8])B('#8fd3ff',.55,.55,.1,s,1.05,1.02,null,{glow:.4})},
 pizza(t,a){C('#e5a84f',1.6,1.6,.3,0,.6,0);C('#f5c542',1.4,1.4,.34,0,.62,0);for(let i=0;i<11;i++){const q=i*2.4,r=.35+(i%3)*.38;C('#c1392b',.22,.22,.1,Math.cos(q)*r,.82,Math.sin(q)*r)}},
 icecream(t,a){C('#d9a05b',.75,.05,1.9,0,.95,0);S('#f291a8',.78,0,2.1,0);S('#fff0c2',.66,0,2.85,0);S('#8a5a35',.52,0,3.45,0);S('#d64541',.18,0,3.95,0)},
 apple(t,a){S('#d64541',1.15,0,1.25,0);C('#8a5a35',.07,.09,.6,0,2.55,0,[0,0,-.25]);B('#57b894',.6,.08,.34,.38,2.62,0,[0,0,.4])},
 headphones(t,a){for(let i=0;i<=14;i++){const q=i/14*Math.PI;S('#3b4050',.19,Math.cos(q)*1.2,1.5+Math.sin(q)*1.3,0)}for(const s of [-1,1]){C('#7b5cff',.6,.6,.45,s*1.2,1.3,0,[0,0,Math.PI/2])}for(let i=0;i<5;i++){const k=(t*.6+i/5)%1;B(COLORS[i],.18,.4,.1,Math.sin(i*5)*1.8,2+k*2,.3,[0,0,.3],{glow:.8,flat:true})}},
 gamepad(t,a){joint([0,1.5,0],[-.5,Math.sin(t)*.2,Math.sin(t*4)*.06],()=>{B('#3b4050',3,1.4,.55,0,0,0,null,{round:.27});for(const s of [-1,1])B('#3b4050',.8,1.3,.55,s*1.25,-.55,0,[0,0,s*.35]);B('#c9d1dc',.55,.18,.2,-.9,.1,.32);B('#c9d1dc',.18,.55,.2,-.9,.1,.32);[[.9,.36,0],[1.16,.1,1],[.64,.1,2],[.9,-.16,3]].forEach(([x,y,i])=>S(COLORS[i],.14,x,y,.3,{glow:Math.floor(t*4)%4==i?1:0}))})},
 windmill(t,a){C('#f4f6fb',.25,.6,3.2,0,1.6,0);S('#e4573d',.25,0,3.2,.35);joint([0,3.2,.45],[0,0,t*2.5],()=>{for(let i=0;i<4;i++)joint([0,0,0],[0,0,i*Math.PI/2],()=>B('#e8d3a2',.42,1.7,.08,0,.95,0))})},
 volcano(t,a){C('#6b4a3f',.55,2.2,2.2,0,1.1,0);C('#ff7b39',.45,.56,.2,0,2.22,0,null,{glow:1});if(a>0)for(let i=0;i<22;i++){const k=(t*.9+rnd(i))%1,q=i*2.4;S(k<.5?'#ff7b39':'#9a93a8',.14+k*.22,Math.cos(q)*k*1.6,2.3+k*2.4-k*k*1.3,Math.sin(q)*k*1.6,{glow:k<.5?1:0})}},
 pyramid(t,a){for(let i=0;i<7;i++){const k=ease(a*2.4-i*.22);if(k>0)B(i%2?'#e8c57a':'#dbb566',3.6-i*.5,.36,3.6-i*.5,0,.18+i*.36+(1-k)*3,0)}},
 bicycle(t,a){for(const x of [-1.1,1.1]){for(let i=0;i<18;i++){const q=i/18*Math.PI*2;S('#23262f',.11,x+Math.cos(q)*.8,.9+Math.sin(q)*.8,0)}for(let i=0;i<3;i++)B('#9aa4b2',1.55,.04,.04,x,.9,0,[0,0,t*5+i*1.05])}B('#e4573d',1.5,.12,.12,-.35,1.35,0,[0,0,.45]);B('#e4573d',1.5,.12,.12,.35,1.35,0,[0,0,-.45]);B('#e4573d',1.5,.12,.12,0,1.75,0);B('#23262f',.55,.16,.3,-.75,2,0);B('#3b4050',.12,.8,.12,1,1.8,0);B('#3b4050',.5,.12,.6,1.05,2.2,0)},
 fire(t,a){for(const r of [.5,-.5])B('#8a5a35',2,.3,.3,0,.18,0,[0,r,0]);for(let i=0;i<16;i++){const k=(t*1.6+rnd(i))%1;S(k<.35?'#ffd23f':k<.7?'#ff9f43':'#e4573d',.55*(1-k)+.06,(rnd(i+2)-.5)*(1-k)*1.3,.5+k*2.6,(rnd(i+4)-.5)*(1-k),{glow:1,flat:true})}},
 water(t,a){S('#3d8fe4',.95,0,1.15,0);C('#3d8fe4',.02,.8,1.3,0,2.2,0);S('#cfeaff',.2,-.4,1.45,.8,{glow:.5});for(let i=0;i<3;i++){const k=(t+i/3)%1;for(let j=0;j<16;j++){const q=j/16*Math.PI*2;S('#8fd3ff',.07,Math.cos(q)*(1+k*1.6),.08,Math.sin(q)*(1+k*1.6))}}},
});
