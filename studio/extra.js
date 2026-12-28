// More places and more objects, on top of world.js.
const sea=(t,c)=>{for(let i=0;i<9;i++)box(80,.06,1.1,i%2?c:'#4fa8e0',[Math.sin(t+i)*.8,.04+Math.sin(t*2+i)*.03,-7-i*2.6],[0,0,0],{flat:true})};
const palm=(x,z,s,t)=>{for(let i=0;i<5;i++)add(cyl(.2*s,.24*s,.8*s),'#a5754a',[x+i*i*.05*s,(.4+i*.75)*s,z],[0,0,-i*.06]);
  for(let i=0;i<6;i++){const q=i*1.05+Math.sin(t)*.1;box(1.9*s,.1*s,.55*s,'#3fae6a',[x+1.2*s+Math.cos(q)*.8*s,3.9*s,z+Math.sin(q)*.8*s],[0,-q,-.3*Math.cos(q)])}};
Object.assign(ENVS,{
 beach(t){SKY=[.99,.76,.55];ground('#f2d79b');sea(t,'#2f86c9');add(sphere(3),'#ffd76a',[5,6,-32],[0,0,0],{flat:true,glow:1});
   for(const [x,z,s] of [[-6,-2,1.1],[6.5,-3,1],[-9,-5,.9]])palm(x,z,s,t);
   add(cyl(.08,.08,3),'#f4f6fb',[4,1.5,.5]);add(cyl(.05,1.8,.8),'#ef6f91',[4,3.2,.5]);box(1.6,.1,2.4,'#3d8fe4',[-4,.08,1.5],[0,.4,0])},
 snow(t){SKY=[.72,.82,.95];ground('#f4f7ff');
   for(const [x,z,r,h] of [[-12,-20,8,11],[2,-24,10,15],[14,-20,8,10]]){add(cyl(.02,r,h),'#8a96b5',[x,h/2,z]);add(cyl(.02,r*.36,h*.36),'#ffffff',[x,h*.83,z+.15])}
   for(let i=0;i<20;i++){const x=(rnd(i)-.5)*30,z=-4-rnd(i+4)*9;if(Math.abs(x)>3)pine(x,z,1)}
   for(const [y,r] of [[.7,.8],[1.8,.55],[2.6,.38]])add(sphere(r),'#ffffff',[-4.6,y,0]);add(cyl(.02,.1,.5),'#ff9f43',[-4.6,2.6,.55],[1.57,0,0])},
 night(t){SKY=[.06,.07,.18];ground('#2c3148');box(80,.06,3.2,'#191c2b',[0,0,4.6]);
   for(let i=-12;i<12;i++)box(1,.02,.14,'#ffd23f',[i*2.4,.05,4.6],[0,0,0],{flat:true,glow:1});
   const C=['#39407a','#4a3b73','#2f5072'];
   for(let i=0;i<22;i++){const x=(i%11-5)*3.3+rnd(i)*1.2,z=-7-Math.floor(i/11)*5,h=3+rnd(i+5)*7;building(x,z,2+rnd(i+9),h,C[i%3]);box(1.6,.14,.1,['#ff4fa3','#41f0ff','#ffe566'][i%3],[x,h*.7,z+1.7],[0,0,0],{flat:true,glow:1})}
   for(let i=0;i<90;i++)add(sphere(.05),'#ffffff',[(rnd(i+1)-.5)*60,9+rnd(i+2)*22,-26],[0,0,0],{flat:true,glow:1});
   add(sphere(1.6),'#fff6c9',[-6,15,-24],[0,0,0],{flat:true,glow:1});
   vehicle(((t*5)%40)-20,4,'#ff4fa3',1);vehicle(20-((t*6+13)%40),5.3,'#41f0ff',-1)},
 desert(t){SKY=[.98,.85,.62];ground('#e8bd73');
   for(const [x,z,s] of [[-9,-18,1.6],[1,-24,2.2],[11,-19,1.3]])for(let i=0;i<6;i++)box((6-i)*s,.7*s,(6-i)*s,i%2?'#d9a65c':'#cf9a50',[x,(.35+i*.7)*s,z]);
   for(const x of [-6,5.5,9]){add(cyl(.3,.34,2.6),'#4f9a5f',[x,1.3,-2.5]);for(const s of [-1,1]){box(.8,.32,.32,'#4f9a5f',[x+s*.5,1.4+s*.3,-2.5]);box(.32,.8,.32,'#4f9a5f',[x+s*.85,1.8+s*.3,-2.5])}}
   add(sphere(2),'#fff0b0',[-8,13,-28],[0,0,0],{flat:true,glow:1})},
 stage(t){SKY=[.07,.05,.13];ground('#241d3a',{grid:true});add(cyl(4.6,4.9,.12),'#3a2f66',[0,.02,0]);
   box(15,7,.3,'#171233',[0,4,-7]);for(let i=0;i<13;i++){const h=1+Math.abs(Math.sin(t*4+i))*3.5;box(.7,h,.1,['#41f0ff','#7b5cff','#ff4fa3'][i%3],[(i-6)*1.05,1+h/2,-6.7],[0,0,0],{flat:true,glow:1})}
   for(const s of [-1,1])for(let i=0;i<3;i++){const x=s*(3+i*2),a=Math.sin(t*1.7+i*2+s)*.4;add(sphere(.3),'#ffffff',[x,8.5,-4],[0,0,0],{glow:1});for(let k=1;k<9;k++)add(sphere(.05+k*.015),'#fff3a8',[x+a*k,8.5-k,-4],[0,0,0],{flat:true,glow:1})}},
 underwater(t){SKY=[.05,.3,.52];ground('#c9b47a');
   for(let i=0;i<24;i++){const x=(rnd(i)-.5)*24,z=-3-rnd(i+9)*10;for(let k=0;k<5;k++)add(sphere(.22),'#2f9e63',[x+Math.sin(t*2+k*.7+i)*.2*k/2,.2+k*.45,z])}
   for(let i=0;i<14;i++){const x=((rnd(i)*30+t*(.8+rnd(i+1)))%30)-15,y=2+rnd(i+2)*7,z=-4-rnd(i+3)*8,c=['#ff9f43','#ffd23f','#ef6f91'][i%3];add(sphere(.4),c,[x,y,z]);add(cyl(.02,.4,.6),c,[x-.6,y,z],[0,0,-1.57])}},
 bedroom(t){SKY=[.16,.12,.3];ground('#5b4a86');box(30,14,.4,'#2e2556',[0,6,-6.5]);
   box(6,.25,1.8,'#c98a5a',[-3.6,1.5,-3]);for(const x of [-6.2,-1])box(.25,1.5,1.5,'#6b4a2f',[x,.75,-3]);
   box(3,1.8,.15,'#151326',[-3.6,2.8,-3.2]);box(2.7,1.5,.05,['#41f0ff','#ff4fa3','#ffd23f'][Math.floor(t*1.5)%3],[-3.6,2.8,-3.1],[0,0,0],{flat:true,glow:.8});
   box(3,1,4,'#e4573d',[5,.6,-3]);box(2.4,.35,.9,'#f4f6fb',[5,1.25,-4.4]);
   for(let i=0;i<24;i++)add(sphere(.11),['#41f0ff','#ff4fa3','#ffe566'][i%3],[(i-11.5)*.55,7.2+Math.sin(i*.9)*.25,-6.1],[0,0,0],{flat:true,glow:Math.floor(t*3+i)%3?1:.3})},
});
const eyes=(x,y,z,d)=>{for(const s of [-d,d])add(sphere(.1),'#1d1a26',[x+s,y,z])};
Object.assign(PROPS,{
 helicopter(t,a){const y=1.6+ease(a)*.8+Math.sin(t*3)*.1;add(sphere(.95),'#e4573d',[0,y,0]);add(sphere(.55),'#cfeaff',[.55,y+.1,0]);box(2,.3,.3,'#e4573d',[-1.6,y+.2,0]);box(.2,.8,.1,'#f4f6fb',[-2.5,y+.5,0]);
   add(cyl(.08,.08,.5),'#3b4050',[0,y+1,0]);box(4.2,.05,.25,'#3b4050',[0,y+1.28,0],[0,t*22,0]);for(const z of [-.55,.55])box(2,.12,.12,'#3b4050',[0,y-1.05,z])},
 ship(t,a){const r=Math.sin(t*2)*.06;joint([0,.9,0],[0,0,r],()=>{box(3.6,.9,1.3,'#3b4050',[0,0,0]);box(3.2,.25,1.34,'#e4573d',[0,-.45,0]);box(1.8,.7,1,'#f4f6fb',[-.3,.8,0]);for(const x of [-.6,.1])add(cyl(.2,.24,.8),'#e4573d',[x,1.55,0])});for(let i=0;i<5;i++)add(sphere(.45),'#4fa8e0',[-2+i,.1+Math.sin(t*4+i)*.08,.7])},
 ufo(t,a){const y=2.6+Math.sin(t*3)*.2;add(sphere(.8),'#8fd3ff',[0,y+.25,0],[0,0,0],{glow:.3});add(cyl(.9,1.8,.45),'#c9d1dc',[0,y,0]);for(let i=0;i<10;i++){const q=i*.628+t*2;add(sphere(.14),COLORS[i%5],[Math.cos(q)*1.6,y-.15,Math.sin(q)*1.6],[0,0,0],{glow:1})}
   if(a>.2)for(let k=1;k<7;k++)add(cyl(.2+k*.13,.24+k*.13,.05),'#fff3a8',[0,y-k*.35,0],[0,0,0],{flat:true,glow:1})},
 dinosaur(t,a){const g=Math.sin(t*5)*.2;add(sphere(1),'#57b894',[0,1.5,0]);for(const s of [-.45,.45])box(.45,1.1,.45,'#3f9d63',[s,.55,0],[s*g,0,0]);box(.55,1.4,.55,'#57b894',[.8,2.4,0],[0,0,-.5]);box(1.3,.8,.8,'#57b894',[1.45,3.2,0]);eyes(1.7,3.4,.42,0);box(.9,.2,.7,'#f4f6fb',[1.65,2.85,0]);
   for(let i=0;i<4;i++)add(cyl(.02,.6-i*.12,.8),'#57b894',[-.9-i*.55,1.4-i*.2,0],[0,0,1.57+g*.3]);for(let i=0;i<5;i++)add(cyl(.02,.2,.45),'#f2b33d',[-.7+i*.35,2.5,0])},
 elephant(t,a){const g=Math.sin(t*4)*.15;add(sphere(1.15),'#9aa4b2',[-.2,1.7,0]);for(const x of [-.8,.4])for(const z of [-.5,.5])add(cyl(.25,.28,1.1),'#8b95a6',[x,.55,z]);add(sphere(.75),'#9aa4b2',[1.1,2.2,0]);for(const z of [-.75,.75])box(.14,1.1,.8,'#b6bfcd',[.95,2.3,z],[z*g,0,0]);
   for(let i=0;i<6;i++)add(sphere(.27-i*.022),'#9aa4b2',[1.75+i*.08+Math.sin(t*3+i*.6)*.05*i,2.1-i*.3,0]);eyes(1.7,2.45,0,0);for(const z of [-.3,.3])add(cyl(.02,.09,.7),'#fffaf0',[1.75,1.65,z],[0,0,-2.3]);add(sphere(.1),'#1d1a26',[1.65,2.45,.45])},
 lion(t,a){animal('#e5a84f',t,.95,1);for(let i=0;i<14;i++){const q=i/14*6.283;add(sphere(.3),'#a5642a',[1.15,2.14+Math.sin(q)*.6,Math.cos(q)*.6])}},
 fish(t,a){joint([Math.sin(t*1.5)*.4,1.8+Math.sin(t*3)*.15,0],[0,Math.sin(t*6)*.08,0],()=>{add(sphere(1.05),'#ff9f43',[0,0,0]);add(cyl(.02,.8,1.1),'#f2763d',[-1.45,0,0],[0,0,-1.57]);box(.7,.7,.12,'#f2763d',[-.1,1.05,0],[0,0,.6]);add(sphere(.24),'#ffffff',[.65,.25,.75]);add(sphere(.11),'#1d1a26',[.72,.25,.98])});for(let i=0;i<5;i++){const k=(t*.6+i/5)%1;add(sphere(.1),'#cfeaff',[1.4+Math.sin(i)*.3,2+k*2,0],[0,0,0],{glow:.6})}},
 penguin(t,a){joint([0,0,0],[0,0,Math.sin(t*5)*.12],()=>{add(sphere(1),'#23262f',[0,1.1,0]);add(sphere(.75),'#f4f6fb',[0,1,.4]);add(sphere(.65),'#23262f',[0,2.3,0]);eyes(0,2.45,.62,.22);add(cyl(.02,.18,.5),'#ff9f43',[0,2.2,.8],[1.57,0,0]);for(const s of [-1,1]){box(.22,1.1,.5,'#23262f',[s*1.05,1.25,0],[0,0,s*(.4+Math.sin(t*7)*.25)]);box(.45,.14,.7,'#ff9f43',[s*.4,.07,.25])}})},
 guitar(t,a){joint([0,1.6,0],[0,0,-.4+Math.sin(t*4)*.08],()=>{add(cyl(.95,.95,.35),'#c1782b',[0,-.5,0],[1.57,0,0]);add(cyl(.7,.7,.36),'#c1782b',[0,.45,0],[1.57,0,0]);add(cyl(.28,.28,.4),'#3b2a1d',[0,-.3,0],[1.57,0,0]);box(.28,1.9,.2,'#8a5a35',[0,1.7,0]);box(.5,.45,.22,'#3b2a1d',[0,2.8,0]);for(const x of [-.08,0,.08])box(.02,2.8,.02,'#f4f6fb',[x,.9,.26],[0,0,0],{flat:true})});for(let i=0;i<4;i++){const k=(t*.7+i/4)%1;add(sphere(.16),COLORS[i],[1.3+Math.sin(i*4+t*3)*.3,1.5+k*2.5,0],[0,0,0],{glow:.8})}},
 drum(t,a){add(cyl(1.3,1.3,1.3),'#e4573d',[0,.9,0]);add(cyl(1.34,1.34,.14),'#f4f6fb',[0,1.62,0]);add(cyl(1.34,1.34,.14),'#c9d1dc',[0,.22,0]);for(const s of [-1,1])box(.14,1.5,.14,'#e8c98a',[s*.7,2.2+Math.abs(Math.sin(t*9+s))*.5,.4],[.3,0,s*.7])},
 watch(t,a){joint([0,1.8,0],[0,Math.sin(t*2)*.4,0],()=>{box(.9,3.2,.2,'#3b4050',[0,0,-.1]);box(1.8,2,.45,'#23262f',[0,0,0],[0,0,0],{round:.4});box(1.5,1.7,.1,'#8fd3ff',[0,0,.24],[0,0,0],{glow:.5,round:.35});box(.12,.6,.08,'#17122b',[0,.25,.32]);box(.5,.12,.08,'#17122b',[.2,0,.32])})},
 radio(t,a){box(3,1.8,1,'#c1782b',[0,1,0]);add(cyl(.6,.6,.12),'#3b2a1d',[-.6,.95,.52],[1.57,0,0]);box(1,.5,.1,'#fff3a8',[.75,1.35,.52],[0,0,0],{glow:.5});for(const x of [.5,1.05])add(cyl(.18,.18,.2),'#3b4050',[x,.65,.55],[1.57,0,0]);box(.07,1.6,.07,'#c9d1dc',[1,2.5,0],[0,0,-.5])},
 ticket(t,a){joint([0,1.7,0],[0,Math.sin(t*2)*.5,.12],()=>{box(3.2,1.6,.14,'#ffd23f',[0,0,0]);box(.06,1.4,.16,'#17122b',[.8,0,0]);label('VIP',-.45,0,.1,1,'#e4573d')})},
 megaphone(t,a){joint([0,1.7,0],[0,0,.25+Math.sin(t*9)*.03],()=>{add(cyl(1,.3,1.8),'#e4573d',[.2,0,0],[0,0,-1.57]);add(cyl(.3,.3,.5),'#f4f6fb',[-.9,0,0],[0,0,1.57]);box(.25,.8,.3,'#3b4050',[-.3,-.7,0])});for(let i=0;i<3;i++){const k=(t*2+i/3)%1;box(.12,.4+k*1.4,.12,'#ffd23f',[1.4+k*1.2,2+k*.4,0],[0,0,.25],{flat:true,glow:1})}},
 gift(t,a){const up=ease(a*1.4)*1.4;box(2,1.6,2,'#ef6f91',[0,.8,0]);box(.35,1.62,2.02,'#ffd23f',[0,.8,0]);box(2.2,.4,2.2,'#ef6f91',[0,1.75+up,0]);for(const s of [-1,1])add(sphere(.32),'#ffd23f',[s*.3,2.15+up,0]);if(up>.3)for(let i=0;i<16;i++){const k=(t+rnd(i))%1;box(.14,.14,.05,COLORS[i%5],[(rnd(i+2)-.5)*3*k,1.7+k*2.6,(rnd(i+3)-.5)*k],[k*9,k*7,0],{flat:true,glow:.8})}},
 key(t,a){joint([0,1.8,0],[0,t,.15],()=>{for(let i=0;i<14;i++){const q=i/14*6.283;add(sphere(.22),'#f5c542',[-.9+Math.cos(q)*.65,Math.sin(q)*.65,0])}box(1.8,.3,.3,'#f5c542',[.6,0,0]);for(const x of [.9,1.35])box(.22,.55,.28,'#f5c542',[x,-.35,0])})},
 umbrella(t,a){const y=Math.sin(t*2)*.1;add(cyl(.08,.08,2.6),'#8a5a35',[0,1.4+y,0]);add(cyl(.06,1.9,1),'#7b5cff',[0,3+y,0]);add(sphere(.14),'#ffd23f',[0,3.55+y,0])},
 diamond(t,a){joint([0,1.9+Math.sin(t*3)*.15,0],[0,t,0],()=>{add(cyl(.8,1.35,.6),'#8fe9ff',[0,.3,0],[0,0,0],{glow:.45});add(cyl(1.35,.03,1.5),'#5fd0f5',[0,-.75,0],[0,0,0],{glow:.3})});for(let i=0;i<6;i++){const q=i+t*2;if(Math.sin(t*6+i*2)>.3)add(sphere(.1),'#ffffff',[Math.cos(q)*1.9,2+Math.sin(q*2),.5],[0,0,0],{flat:true,glow:1})}},
 hourglass(t,a){const k=clamp(a);for(const y of [.15,3.05])box(1.8,.3,1.2,'#8a5a35',[0,y,0]);add(cyl(.12,.75,1.3),'#cfeaff',[0,.95,0]);add(cyl(.75,.12,1.3),'#cfeaff',[0,2.25,0]);add(sphere(.12+k*.45),'#f2b33d',[0,.55+k*.3,.55]);add(sphere(.57-k*.45),'#f2b33d',[0,2.5,.55]);box(.07,1,.07,'#f2b33d',[0,1.4,.6],[0,0,0],{flat:true})},
 calendar(t,a){box(2.6,2.6,.3,'#f4f6fb',[0,1.6,0]);box(2.62,.6,.34,'#e4573d',[0,2.65,0]);for(let i=0;i<12;i++){const on=i===Math.floor(a*11);box(.42,.36,.1,on?'#ffd23f':'#c9d1dc',[-.84+(i%4)*.56,1.95-Math.floor(i/4)*.55,.18],[0,0,0],{glow:on?1:0})}},
 console(t,a){box(.9,3,2,'#f4f6fb',[-.6,1.5,0],[0,0,.04]);box(.5,2.8,1.9,'#23262f',[0,1.45,0]);box(.06,2.4,.08,'#41f0ff',[0,1.5,.99],[0,0,0],{flat:true,glow:1});joint([1.3,.55,.6],[-.5,-.3,0],()=>{box(1.4,.7,.3,'#f4f6fb',[0,0,0]);for(const s of [-.4,.4])add(sphere(.14),'#3b4050',[s,.05,.2])})},
 sportscar(t,a){const x=(1-ease(a*1.3))*-7;box(3.3,.5,1.5,'#ffd23f',[x,.65,0]);box(1.4,.5,1.3,'#ffd23f',[x-.3,1.1,0]);box(1.2,.36,1.34,'#23262f',[x-.3,1.12,0]);box(.3,.1,1.6,'#23262f',[x-1.6,1.25,0]);for(const s of [-1.1,1.1])add(cyl(.42,.42,1.7),'#23262f',[x+s,.42,0],[1.57,0,0]);if(a<.8)for(let i=0;i<5;i++)box(1+i*.2,.06,.06,'#ffffff',[x-2.6-i*.2,.5+i*.22,.4],[0,0,0],{flat:true,glow:1})},
 mountain(t,a){for(const [x,r,h] of [[-.8,1.7,2.8],[.9,1.3,2]]){add(cyl(.02,r,h),'#8a96b5',[x,h/2,0]);add(cyl(.02,r*.38,h*.38),'#ffffff',[x,h*.83,.05])}box(.08,.9,.08,'#3b4050',[-.8,3.2,0]);box(.6,.4,.06,'#e4573d',[-.5,3.4,0],[0,Math.sin(t*8)*.3,0])},
 tennis(t,a){const y=Math.abs(Math.sin(t*5))*1.6;joint([-.7,1.9,0],[0,0,.5+Math.sin(t*5)*.4],()=>{for(let i=0;i<22;i++){const q=i/22*6.283;add(sphere(.13),'#e4573d',[Math.cos(q)*.85,Math.sin(q)*1.1,0])}for(const k of [-.4,0,.4]){box(.03,1.9,.03,'#f4f6fb',[k,0,0]);box(1.5,.03,.03,'#f4f6fb',[0,k*1.6,0])}box(.25,1.4,.25,'#3b4050',[0,-1.8,0])});add(sphere(.4),'#d9f24f',[1.2,.5+y,0])},
});
