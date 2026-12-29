// More places and objects for the Guess it, Versus and Countdown formats, and everyday scenes.
const flat={flat:true},lit={flat:true,glow:1};
function crowd(z,t,cols){for(let r=0;r<3;r++){box(30,.6,1.1,r%2?'#2b2647':'#39325c',[0,.3+r*.7,z-r*1.1]);
  for(let i=0;i<30;i++){const x=(i-14.5)*.95,j=Math.abs(Math.sin(t*6+i*1.7+r))*.3;add(sphere(.23),cols[(i+r)%cols.length],[x,.9+r*.7+j,z-r*1.1]);
    if((i+r)%5===0)box(.06,.5,.06,'#f4f6fb',[x+.2,1.3+r*.7+j,z-r*1.1],[0,0,Math.sin(t*5+i)*.5],flat)}}}
function beam(x,z,c,sway){for(let i=0;i<7;i++)add(sphere(.07+i*.012),c,[x+sway*i*.45,9-i*1.15,z],[0,0,0],lit);box(.9,.6,.7,'#23262f',[x,9.6,z])}
Object.assign(ENVS,{
 arena(t){SKY=[.08,.06,.16];ground('#2b2647');box(6,.1,7,'#d1495b',[-3.05,.03,0],[0,0,0],flat);box(6,.1,7,'#2f6fd6',[3.05,.03,0],[0,0,0],flat);box(.14,.14,7,'#ffffff',[0,.08,0],[0,0,0],lit);
   crowd(-8,t,['#ffd23f','#ef6f91','#57b894','#8fd3ff','#ffffff']);for(const [x,c] of [[-6,'#ff6b6b'],[6,'#6bb6ff']])beam(x,-6,c,-Math.sign(x)*Math.sin(t*1.4)*.8);
   for(const s of [-1,1])for(let i=0;i<4;i++)box(.2,.2,.2,s<0?'#ff6b6b':'#6bb6ff',[s*6.6,.2,-4+i*2.2],[t,t*2,0],lit)},
 quizshow(t){SKY=[.1,.04,.22];ground('#24134a');for(let r=1;r<4;r++)for(let i=0;i<36;i++){const q=i/36*6.283;box(.22,.06,.22,(i+Math.floor(t*6))%3?'#5b3fa8':'#ffd23f',[Math.cos(q)*r*2,.04,Math.sin(q)*r*1.4],[0,q,0],lit)}
   box(22,13,.4,'#2e1760',[0,6,-9]);for(let i=0;i<24;i++){const q=i/24*6.283+t*.4;add(sphere(.24),(i+Math.floor(t*5))%2?'#ffd23f':'#ff4fa3',[Math.cos(q)*3.6,5+Math.sin(q)*3.6,-8.6],[0,0,0],lit)}
   for(let i=0;i<9;i++){const x=(i-4)*2.2;label('?',x,1.2+Math.abs(x)*.5+Math.sin(t*2+i)*.3,-7,1.1,['#7b5cff','#ef6f91','#3d8fe4'][i%3])}
   for(const x of [-5,5])beam(x,-5,'#c9a8ff',-Math.sign(x)*(.5+Math.sin(t*2)*.4))},
 podium(t){SKY=[.13,.09,.05];ground('#3a2a18');box(26,14,.4,'#4a3015',[0,6,-9]);
   for(let i=-6;i<=6;i++)box(.5,13,.2,i%2?'#6b431c':'#8a5a22',[i*1.5,6,-8.7]);
   for(let i=0;i<60;i++){const k=(t*.35+rnd(i))%1;box(.16,.24,.04,['#ffd23f','#ffe9a8','#ff9f43'][i%3],[(rnd(i+2)-.5)*14,10-k*10,-3-rnd(i+5)*4],[t*3+i,t*2,i],flat)}
   for(const x of [-5.5,5.5])beam(x,-5,'#ffe9a8',-Math.sign(x)*(.6+Math.sin(t)*.3))},
 market(t){SKY=[.99,.83,.6];ground('#c9a27a');for(let i=-3;i<=3;i++){const x=i*3.6,c=['#e4573d','#3d8fe4','#57b894','#f2b33d'][(i+3)%4];
     box(3,1.2,1.4,'#8a5a35',[x,.6,-5]);for(const d of [-1.4,1.4])box(.12,2.8,.12,'#6b4a2f',[x+d,1.4,-5.6]);
     for(let k=0;k<6;k++)box(.52,.14,2,k%2?'#fff6e8':c,[x-1.3+k*.52,2.95,-5],[.28,0,0]);
     for(let k=0;k<9;k++)add(sphere(.19),['#ff7b39','#d64541','#57b894','#ffd23f'][(k+i+4)%4],[x-1.1+(k%5)*.55,1.35+Math.floor(k/5)*.25,-4.7])}
   for(let i=0;i<14;i++)building((i-7)*3.2,-11,2.4,4+rnd(i)*4,['#f4a261','#e76f7a','#b9a3e8'][i%3]);
   for(let i=0;i<18;i++)add(sphere(.13),['#ffd23f','#ff4fa3','#41f0ff'][i%3],[(i-9)*.8,5.4+Math.sin(i*.7)*.3,-4],[0,0,0],lit)},
 rooftop(t){SKY=[.98,.6,.45];ground('#5a5468');for(const x of [-7,7])box(.4,1,9,'#8a829c',[x,.5,-1]);box(14,1,.4,'#8a829c',[0,.5,-5.5]);
   for(let i=0;i<20;i++){const x=(i-10)*2.4;building(x,-15-rnd(i)*6,2,3+rnd(i+3)*9,['#4a3b73','#6b4a7a','#39407a'][i%3])}
   add(sphere(3.2),'#ffd76a',[-6,7,-34],[0,0,0],lit);box(1.6,1,1.2,'#9aa4b2',[5,.5,-3]);add(cyl(.05,.05,3),'#c9d1dc',[-5,1.5,-3]);for(let i=0;i<3;i++)box(1.2-i*.3,.06,.06,'#c9d1dc',[-5,2.4+i*.3,-3]);
   cloud(-6+t*.4,10,-20)},
});
const wheel=(x,z,r,y)=>{add(cyl(r,r,.3),'#23262f',[x,y??r,z],[Math.PI/2,0,0]);add(cyl(r*.45,r*.45,.34),'#c9d1dc',[x,y??r,z],[Math.PI/2,0,0])};
Object.assign(PROPS,{
 auto(t){const b=Math.sin(t*14)*.03;box(2.5,.9,1.5,'#2f9e63',[0,.95+b,0]);box(1.9,.9,1.4,'#ffd23f',[-.2,1.8+b,0],[0,0,0],{round:.4});box(.9,.55,1.44,'#23262f',[-.1,1.75+b,0]);box(.5,.7,1.1,'#2f9e63',[1.4,.95+b,0]);add(sphere(.16),'#fff6c9',[1.68,1.05+b,0],[0,0,0],lit);wheel(1.35,0,.4);for(const z of [-.75,.75])wheel(-.8,z,.45)},
 scooter(t){const b=Math.sin(t*12)*.03;box(1.6,.2,.6,'#e4573d',[0,.6+b,0]);box(.9,.7,.65,'#e4573d',[-.75,1+b,0]);box(.8,.18,.55,'#23262f',[-.75,1.45+b,0]);box(.2,1.5,.5,'#e4573d',[.85,1.25+b,0],[0,0,.25]);box(.1,.1,1.1,'#3b4050',[.65,2.05+b,0]);add(sphere(.18),'#fff6c9',[.8,1.95+b,0],[0,0,0],lit);wheel(-1,0,.45);wheel(1.05,0,.45)},
 earth(t){const y=1.8;add(sphere(1.5),'#3d8fe4',[0,y,0]);for(let i=0;i<14;i++){const q=i*2.4+t*.7,v=Math.sin(i*5)*.8,r=Math.cos(Math.asin(v))*1.32;add(sphere(.34+rnd(i)*.2),'#57b894',[Math.cos(q)*r,y+v*1.32,Math.sin(q)*r])}},
 mars(t){const y=1.8;add(sphere(1.3),'#d9653b',[0,y,0]);for(let i=0;i<16;i++){const q=i*2.4+t*.7,v=Math.sin(i*3)*.85,r=Math.cos(Math.asin(v))*1.2;add(sphere(.16+rnd(i)*.2),i%3?'#b84a28':'#e8875a',[Math.cos(q)*r,y+v*1.2,Math.sin(q)*r])}add(cyl(.25,.55,.25),'#f4f6fb',[0,y+1.27,0])},
 jupiter(t){const y=1.9;add(sphere(1.6),'#e8c9a0',[0,y,0]);for(const [dy,c] of [[-.9,'#b9805a'],[-.35,'#d9a878'],[.25,'#b9805a'],[.8,'#d9a878']]){const r=Math.sqrt(1.6*1.6-dy*dy)+.015;add(cyl(r,r,.2),c,[0,y+dy,0],[0,0,0],flat)}add(sphere(.3),'#c1442e',[Math.sin(t*.8)*1.4,y-.5,Math.abs(Math.cos(t*.8))*1.4])},
 saturn(t){const y=1.9;add(sphere(1.25),'#e9d199',[0,y,0]);for(const [r,c] of [[1.75,'#c9ab74'],[2.1,'#f0dcae']])for(let i=0;i<60;i++){const q=i/60*6.283+t*.5;add(sphere(.12),c,[Math.cos(q)*r,y+Math.cos(q)*r*.28,Math.sin(q)*r*.8],[0,0,0],flat)}},
 uranus(t){const y=1.9;add(sphere(1.2),'#8fe0e0',[0,y,0]);for(let i=0;i<44;i++){const q=i/44*6.283+t*.4;add(sphere(.07),'#dff8f8',[Math.cos(q)*.45,y+Math.sin(q)*1.85,Math.sin(q)*1.2],[0,0,0],flat)}},
 sun(t){const y=2;add(sphere(1.4),'#ffb627',[0,y,0],[0,0,0],{glow:1});for(let i=0;i<22;i++){const q=i/22*6.283+t*.6,r=1.8+Math.sin(t*5+i)*.2;add(sphere(.16),'#ff7b39',[Math.cos(q)*r,y+Math.sin(q)*r,0],[0,0,0],lit)}},
 octopus(t){const y=1.9;add(sphere(1.15),'#ef6f91',[0,y+.3,0]);for(const s of [-1,1]){add(sphere(.3),'#ffffff',[s*.42,y+.35,.98]);add(sphere(.15),'#1d1a26',[s*.42+Math.sin(t*2)*.05,y+.35,1.24],[0,0,0],flat)}
   for(let a=0;a<8;a++){const q=a/8*6.283+.4;for(let i=1;i<8;i++){const w=Math.sin(t*5-i*.8+a)*.16*i*.4,r=.55+i*.23;add(sphere(.3-i*.025),i%2?'#ef6f91':'#d9527a',[Math.cos(q)*r+w*Math.sin(q),Math.max(.15,y-.45-i*.24+Math.sin(t*3+a)*.1),Math.sin(q)*r-w*Math.cos(q)])}}},
 stopwatch(t){const y=1.7;add(cyl(1.35,1.35,.4),'#c9d1dc',[0,y,0],[Math.PI/2,0,0]);add(cyl(1.12,1.12,.45),'#ffffff',[0,y,0],[Math.PI/2,0,0]);box(.4,.4,.3,'#e4573d',[0,y+1.55,0]);for(let i=0;i<12;i++){const q=i/12*6.283;box(.07,.18,.05,'#23262f',[Math.sin(q)*.9,y+Math.cos(q)*.9,.25],[0,0,-q],flat)}
   const q=t*4;box(.09,.9,.06,'#e4573d',[Math.sin(q)*.4,y+Math.cos(q)*.4,.3],[0,0,-q],flat);add(sphere(.11),'#23262f',[0,y,.3])},
 telescope(t){for(const [x,z] of [[-.6,.4],[.6,.4],[0,-.6]])box(.12,1.7,.12,'#6b4a2f',[x*.7,.8,z*.7],[z*.35,0,-x*.35]);joint([0,1.8,0],[0,0,.6+Math.sin(t)*.08],()=>{add(cyl(.32,.42,2.4),'#3d5fe4',[0,.3,0]);add(cyl(.46,.46,.2),'#f5c542',[0,1.55,0]);add(cyl(.18,.18,.4),'#23262f',[0,-1.05,0])})},
 microscope(t){box(1.8,.25,1.3,'#3b4050',[0,.13,0]);box(.35,2.4,.4,'#c9d1dc',[-.6,1.4,0],[0,0,-.18]);joint([0,2.4,0],[0,0,-.5],()=>{add(cyl(.28,.32,1.4),'#f4f6fb',[0,0,0]);add(cyl(.2,.2,.3),'#23262f',[0,.85,0])});box(1.2,.14,1,'#23262f',[.15,1.2,0]);add(sphere(.16),'#57ffcb',[.2,1.35,0],[0,0,0],lit)},
 magnet(t){for(let i=0;i<=12;i++){const q=Math.PI+i/12*Math.PI;add(sphere(.34),'#e4573d',[Math.cos(q)*.95,1.9+Math.sin(q)*.95,0])}for(const s of [-1,1]){box(.66,.9,.66,'#e4573d',[s*.95,2.3,0]);box(.68,.4,.68,'#c9d1dc',[s*.95,2.95,0])}
   for(let i=0;i<9;i++){const k=(t*1.2+i/9)%1;box(.16,.16,.16,'#9aa4b2',[(rnd(i)-.5)*3*(1-k),3.3+(1-k)*1.6,(rnd(i+4)-.5)*(1-k)],[t*4+i,t*3,0])}},
 vr(t){joint([0,1.8,0],[0,Math.sin(t*1.2)*.6,0],()=>{box(2.4,1.2,1,'#f4f6fb',[0,0,0],[0,0,0],{round:.4});box(2.1,.8,.2,'#23262f',[0,0,.5]);for(const s of [-1,1])add(sphere(.16),'#41f0ff',[s*.55,0,.62],[0,0,0],lit);for(let i=0;i<=10;i++){const q=Math.PI+i/10*Math.PI;add(sphere(.13),'#3b4050',[Math.cos(q)*1.25,0,Math.sin(q)*1.3])}})},
 treasure(t,a){box(2.6,1.2,1.6,'#8a5a35',[0,.6,0]);for(const x of [-.9,.9])box(.2,1.25,1.65,'#f5c542',[x,.6,0]);joint([0,1.2,-.8],[-ease(a*1.8)*1.9,0,0],()=>{box(2.6,.5,1.6,'#a86b3c',[0,.2,.8]);box(.45,.45,.15,'#f5c542',[0,.05,1.62])});
   if(a>.3)for(let i=0;i<16;i++){const k=(t*.8+rnd(i))%1;add(cyl(.18,.18,.06),'#ffd23f',[(rnd(i+1)-.5)*2.4,1.2+k*2.2-k*k*1.6,(rnd(i+2)-.5)*1.4],[t*5+i,0,t*3],{glow:.6})}},
 solar(t){add(cyl(.12,.16,1.4),'#9aa4b2',[0,.7,0]);joint([0,1.6,0],[-.6,Math.sin(t*.8)*.3,0],()=>{box(3,.12,2,'#c9d1dc',[0,0,0]);for(let i=0;i<4;i++)for(let j=0;j<3;j++)box(.64,.06,.55,'#2f4fb0',[-1.08+i*.72,.1,-.62+j*.62],[0,0,0],{glow:(i+j)%3===Math.floor(t*4)%3?.6:.1})})},
 balloon(t){const y=2.4+Math.sin(t*1.6)*.3;add(sphere(1.35),'#e4573d',[0,y+.6,0]);for(let i=0;i<10;i++){const q=i/10*6.283+t*.4;add(sphere(.45),i%2?'#ffd23f':'#e4573d',[Math.cos(q)*1.05,y+.55,Math.sin(q)*1.05])}for(const s of [-.35,.35])box(.04,1.1,.04,'#6b4a2f',[s,y-.9,0]);box(.9,.55,.9,'#8a5a35',[0,y-1.6,0])},
});
