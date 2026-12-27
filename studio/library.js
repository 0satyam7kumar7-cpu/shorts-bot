// Ready-made objects. Each is drawn at the origin, standing on y=0, about 3 units big.
// t = seconds in the shot, a = progress of the object's own action (0..1).
const COLORS=['#7b5cff','#ef6f91','#57b894','#f2b33d','#3d8fe4'];
const ball=(r,c,p,o)=>add(sphere(r),c,p,[0,0,0],o);
const tube=(rt,rb,h,c,p,r,o)=>add(cyl(rt,rb,h),c,p,r||[0,0,0],o);
const PROPS={
 gpu(t,a){const k=.62;place([0,0,0],k,0,()=>gpuCard(a,t*9))},
 chip(t,a){box(2.6,.3,2.6,'#2f9e63',[0,.2,0]);box(1.5,.3,1.5,'#c9d1dc',[0,.5,0]);box(1,.2+a*.2,1,'#7b5cff',[0,.72+a*.6,0],[0,a*3,0],{glow:a*.8});
   for(let i=0;i<6;i++)for(const s of [-1,1]){box(.16,.08,.45,'#f2c14e',[-.9+i*.36,.12,s*1.4]);box(.45,.08,.16,'#f2c14e',[s*1.4,.12,-.9+i*.36])}},
 phone(t,a){box(1.7,3.2,.24,'#23262f',[0,1.6,0]);box(1.5,2.85,.1,'#8fd3ff',[0,1.6,.11],[0,0,0],{glow:.3});
   for(let i=0;i<12;i++){const k=pop(a*2-i*.08);if(k>0)box(.34*k,.34*k,.1,COLORS[i%5],[-.45+(i%3)*.45,2.65-Math.floor(i/3)*.5,.19])}},
 coins(t,a){[[-1,5],[0,8],[1,11]].forEach(([x,n],s)=>{for(let i=0;i<n;i++){const k=clamp(a*2.2-s*.35-i*.06);if(k>0)tube(.45,.45,.18,'#f5c542',[x*1.05,.1+i*.2+(1-ease(k))*3,0])}})},
 rocket(t,a){const y=ease(a)*1.8;tube(.55,.55,2,'#f4f6fb',[0,1.5+y,0]);tube(.02,.55,.9,'#e4573d',[0,2.95+y,0]);ball(.25,'#3d8fe4',[0,1.9+y,.5]);
   for(const s of [-1,1])box(.5,.8,.14,'#e4573d',[s*.7,.8+y,0],[0,0,-s*.35]);
   if(a>0)for(let i=0;i<9;i++){const p=(t*3+i/9)%1;ball(.3*(1-p)+.08,i%2?'#ff9f43':'#ffd23f',[Math.sin(i*9)*.3*p,y+.45-p*1.3,Math.cos(i*7)*.2],{glow:1,flat:true})}},
 brain(t,a){for(let i=0;i<26;i++){const u=i*2.4,v=1-2*(i+.5)/26,r=Math.sqrt(1-v*v);const on=a>0&&Math.sin(t*7+i)>.6;
     ball(.48,on?'#ffd23f':'#f291a8',[Math.cos(u)*r*1.1,1.6+v*.75,Math.sin(u)*r*.85],{glow:on?.8:0})}tube(.22,.3,.8,'#d9778f',[0,.4,0])},
 train(t,a){const x=(1-ease(a))*-4;for(let i=0;i<9;i++)box(.18,.08,1.4,'#8a6a45',[-2.4+i*.6,.05,0]);
   for(let c=0;c<3;c++){const cx=x-1.5+c*1.5;box(1.3,.8,.9,['#e4573d','#f2b33d','#3d8fe4'][c],[cx,.8,0]);box(1.1,.3,.92,'#cfeaff',[cx,.95,0]);
     for(const s of [-.4,.4])tube(.24,.24,1.05,'#23262f',[cx+s,.34,0],[Math.PI/2,0,0])}},
 burger(t,a){[['#d9973f',.5,1.2],['#6b3f26',.35,1.25],['#f5c542',.12,1.35],['#d64541',.18,1.2],['#57b894',.16,1.4],['#e5a84f',.6,1.2]].reduce((y,[c,h,r],i)=>{
     tube(r*(i==5?.6:1),r,h,c,[0,y+h/2+i*ease(a)*.3,0]);return y+h},0)},
 robot(t,a){robot(0,0,0,1.7,'#3d8fe4',t,a>0)},
 army(t,a){for(let i=0;i<8;i++)for(let j=0;j<5;j++){const k=pop(a*3-(i+j)*.12);if(k>0)robot((i-3.5)*.55,Math.abs(Math.sin(t*6+i+j))*.2,(j-2)*.6,.36*k,COLORS[(i+j)%5],t,true)}},
 screen(t,a){place([0,0,0],.6,0,()=>screen(0,3.5,0,(i,j)=>(a*2.5-((i*7+j*13)%11)*.1)))},
 bulb(t,a){tube(.45,.45,.6,'#9aa4b2',[0,.5,0]);ball(1.05,a>.3?'#ffe566':'#dfe8f0',[0,1.75,0],{glow:a>.3?.9:0});
   if(a>.3)for(let i=0;i<8;i++){const q=i/8*Math.PI*2;box(.5,.1,.1,'#ffd23f',[Math.cos(q)*1.6,1.75+Math.sin(q)*1.6,0],[0,0,q],{glow:1})}},
 globe(t,a){tube(.8,1,.2,'#8a6a45',[0,.1,0]);ball(1.25,'#3d8fe4',[0,1.6,0]);
   for(let i=0;i<14;i++){const u=i*2.4+t,v=Math.sin(i*5)*.7,r=Math.sqrt(1-v*v);ball(.34,'#57b894',[Math.cos(u)*r*1.02,1.6+v*1.02,Math.sin(u)*r*1.02])}},
 clock(t,a){tube(1.4,1.4,.35,'#e4573d',[0,1.6,0],[Math.PI/2,0,0]);tube(1.15,1.15,.1,'#fffaf0',[0,1.6,.19],[Math.PI/2,0,0]);
   for(const [len,sp,w] of [[.9,4,.09],[.6,.6,.14]]){const q=-t*sp*(a>0?1:.2);box(w,len,.08,'#23262f',[-Math.sin(q)*len/2,1.6+Math.cos(q)*len/2,.3],[0,0,q])}},
 chart(t,a){box(3.4,.15,1,'#3b4050',[0,.08,0]);[.7,1.3,1.9,3].forEach((h,i)=>{const k=Math.max(.05,ease(a*2-i*.3))*h;box(.55,k,.55,COLORS[i],[-1.2+i*.8,.15+k/2,0])})},
 mystery(t,a){box(2,2,2,'#7b5cff',[0,1.05+Math.abs(Math.sin(t*5))*.2,0],[0,Math.sin(t*2)*.35,0]);label('?',0,1.2,1.15,1.4,'#f2b33d')},
 trophy(t,a){box(1.4,.4,1,'#8a6a45',[0,.2,0]);tube(.18,.3,.8,'#f5c542',[0,.8,0]);tube(.95,.35,1.3,'#f5c542',[0,1.85,0],null,{glow:a*.3});
   for(const s of [-1,1])box(.5,.16,.16,'#f5c542',[s*1.05,2.05,0],[0,0,s*.4])},
 books(t,a){for(let i=0;i<5;i++){const k=ease(a*2.5-i*.3);box(2.2-i*.12,.4,1.5,COLORS[i],[Math.sin(i*4)*.15,.22+i*.42+(1-k)*4,0],[0,Math.sin(i*3)*.25,0])}},
 tree(t,a){const k=.3+.7*ease(a);tube(.25*k,.4*k,1.6*k,'#8a5a35',[0,.8*k,0]);for(const [x,y,z,r] of [[0,2.3,0,1],[-.7,1.8,0,.7],[.7,1.9,0,.7],[0,1.9,.6,.6]])ball(r*k,'#4cae6a',[x*k,y*k,z*k])},
 car(t,a){const x=(1-ease(a))*-3.5;box(2.8,.7,1.3,'#e4573d',[x,.75,0]);box(1.5,.65,1.2,'#e4573d',[x-.15,1.4,0]);box(1.3,.45,1.24,'#cfeaff',[x-.15,1.42,0]);
   for(const s of [-.9,.9])tube(.4,.4,1.5,'#23262f',[x+s,.4,0],[Math.PI/2,0,0])},
 football(t,a){const y=Math.abs(Math.sin(t*4))*1.4;ball(.9,'#f4f6fb',[0,.9+y,0]);for(let i=0;i<8;i++){const u=i*2.4+t*3,v=1-2*(i+.5)/8,r=Math.sqrt(1-v*v);ball(.25,'#23262f',[Math.cos(u)*r*.75,.9+y+v*.75,Math.sin(u)*r*.75])}},
 bat(t,a){box(.5,2,.2,'#d9b06a',[-.5,1.2,0],[0,0,-.5+Math.sin(t*5)*.3]);tube(.11,.11,1,'#8a5a35',[-1.15,2.4,0],[0,0,-.5]);ball(.35,'#d64541',[1.6-((t*1.5)%1)*2,1.5,0])},
 heart(t,a){const k=1+Math.abs(Math.sin(t*5))*.12;for(const s of [-1,1]){ball(.75*k,'#e8435a',[s*.55,2,0]);}box(1.5*k,1.5*k,1.1,'#e8435a',[0,1.45,0],[0,0,Math.PI/4],{round:.35})},
 server(t,a){box(2,3,1.2,'#3b4050',[0,1.5,0]);for(let i=0;i<7;i++){box(1.7,.28,.1,'#23262f',[0,.4+i*.37,.62]);ball(.07,Math.sin(t*8+i*2)>0?'#57ff9a':'#ff9f43',[.65,.4+i*.37,.7],{glow:1,flat:true})}},
 battery(t,a){tube(.9,.9,2.6,'#3b4050',[0,1.4,0]);tube(.3,.3,.3,'#c9d1dc',[0,2.85,0]);for(let i=0;i<4;i++)if(a*4>i)box(1.5,.45,.3,'#57ff9a',[0,.55+i*.56,.8],[0,0,0],{glow:.8})},
 magnifier(t,a){const x=Math.sin(t*2.5);for(let i=0;i<20;i++){const q=i/20*Math.PI*2;ball(.2,'#3b4050',[x+Math.cos(q),2+Math.sin(q),0])}box(.3,1.5,.3,'#8a5a35',[x+1.15,.85,0],[0,0,.7])},
 lock(t,a){const up=ease(a)*.5;box(2,1.7,.8,'#f5c542',[0,.9,0]);for(const s of [-.6,.6])tube(.18,.18,1,'#c9d1dc',[s,2.2+up,0]);box(1.55,.36,.36,'#c9d1dc',[0,2.75+up,0]);ball(.24,'#23262f',[0,1,.42])},
};
// draw something, then move / scale / turn all of it together
function place(p,s,ry,fn){const n=items.length;fn();const m=model(p,[0,ry,0]);for(const i of [0,1,2,4,5,6,8,9,10])m[i]*=s;
  for(let i=n;i<items.length;i++)items[i].pm=items[i].pm?mul(m,items[i].pm):m}
