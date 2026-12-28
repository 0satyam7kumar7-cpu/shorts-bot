// "How it works" diagrams. Optional: a shot uses one only when its `mechanism` field names it.
// Each draws on the 1080x1920 canvas between y=480 and y=1300; t = seconds since the diagram appeared.
const MINK='#17122b';
function slab(x,y,w,h,color,text,size=40,on=true){ // a raised block, centred on x,y
  ui.fillStyle=MINK;ui.beginPath();ui.roundRect(x-w/2+12,y-h/2+16,w,h,26);ui.fill();
  ui.fillStyle=color;ui.strokeStyle=MINK;ui.lineWidth=7;ui.beginPath();ui.roundRect(x-w/2,y-h/2,w,h,26);ui.fill();ui.stroke();
  if(!on){ui.fillStyle='rgba(20,16,40,.45)';ui.beginPath();ui.roundRect(x-w/2,y-h/2,w,h,26);ui.fill()}
  if(text)write2d(text,x,y,size,'#fff',w-24)}
function write2d(text,x,y,size=40,color='#fff',max=1000){ui.font=`900 ${size}px sans-serif`;ui.textAlign='center';ui.textBaseline='middle';
  ui.lineJoin='round';ui.lineWidth=size*.18;ui.strokeStyle=MINK;ui.strokeText(text,x,y,max);ui.fillStyle=color;ui.fillText(text,x,y,max)}
function pin(x,y,r,color,text){ui.fillStyle=color;ui.strokeStyle=MINK;ui.lineWidth=5;ui.beginPath();ui.arc(x,y,r,0,7);ui.fill();ui.stroke();if(text)write2d(text,x,y,r*1.1)}
function wire2d(points,color='#8fa0d8',width=16){ui.strokeStyle=color;ui.lineWidth=width;ui.lineCap='round';ui.lineJoin='round';ui.beginPath();points.forEach(([x,y],i)=>i?ui.lineTo(x,y):ui.moveTo(x,y));ui.stroke()}
function along2d(points,k){const L=points.slice(1).map((p,i)=>Math.hypot(p[0]-points[i][0],p[1]-points[i][1]));let d=((k%1)+1)%1*L.reduce((a,b)=>a+b,0);
  for(let i=0;i<L.length;i++){if(d<=L[i])return [points[i][0]+(points[i+1][0]-points[i][0])*d/L[i],points[i][1]+(points[i+1][1]-points[i][1])*d/L[i]];d-=L[i]}return points[points.length-1]}
function flow2d(points,t,color,n=4,speed=.35,r=17){wire2d(points);for(let i=0;i<n;i++){const [x,y]=along2d(points,t*speed+i/n);pin(x,y,r,color)}}
const step2d=(t,n,each=1.6)=>Math.floor(t/each)%n;
function waves2d(x,y,t,dir,color){for(let i=0;i<4;i++){const k=(t*.9+i/4)%1;ui.strokeStyle=color;ui.globalAlpha=1-k;ui.lineWidth=12;ui.beginPath();ui.arc(x,y,40+k*260,dir-.7,dir+.7);ui.stroke();ui.globalAlpha=1}}

const MECHS={
 cpu:['HOW A CPU WORKS',t=>{const i=step2d(t,4),pos=[[540,610],[850,890],[540,1170],[230,890]],names=['1 FETCH','2 DECODE','3 EXECUTE','4 STORE'];
   flow2d([...pos,pos[0]],t,'#ffd23f',4,1/6.4);pos.forEach(([x,y],k)=>slab(x,y,300,150,['#3d8fe4','#7b5cff','#e4573d','#2f9e63'][k],names[k],46,k===i));
   write2d(['GET "2 + 3"','IT MEANS ADD','2 + 3 = 5','SAVE 5'][i],540,890,52,'#ffd23f',300)}],
 gpu:['CPU vs GPU',t=>{for(const [y,name,para] of [[700,'CPU: FEW CORES',false],[1090,'GPU: MANY CORES',true]]){write2d(name,540,y-170,48,'#ffd23f');
     const done=para?Math.floor(t%4*40):Math.floor(t%4*9);for(let i=0;i<96;i++){const c=i%16,r=Math.floor(i/16),on=para?c*6<done*.6:i<done;
       ui.fillStyle=on?`hsl(${c*22},85%,62%)`:'#2c2752';ui.fillRect(150+c*49,y-120+r*42,43,36)}}
   write2d('one after another',540,850,38);write2d('all together',540,1272,38)}],
 ram:['STORAGE → RAM → CPU',t=>{const P=[[220,890],[540,890],[860,890]];flow2d(P,t,'#ffd23f',4,.3);
   slab(220,890,240,300,'#7b5cff','STORAGE',40);slab(540,890,230,220,'#2f9e63','RAM',52);slab(860,890,230,230,'#e4573d','CPU',56);
   write2d('keeps files',220,1100,34);write2d('quick, temporary',540,1060,34);write2d('does the work',860,1060,34)}],
 internet:['HOW DATA TRAVELS',t=>{const A=[150,890],B=[930,890],routes=[[A,[400,620],[700,660],B],[A,[540,890],B],[A,[380,1160],[720,1130],B]];
   routes.forEach(r=>wire2d(r));[[400,620],[700,660],[540,890],[380,1160],[720,1130]].forEach(([x,y])=>slab(x,y,110,80,'#7b5cff','',0));
   routes.forEach((r,i)=>{const [x,y]=along2d(r,Math.min(.999,((t*.28+i*.09)%1)));pin(x,y,36,['#ffd23f','#ef6f91','#57b894'][i],String(i+1))});
   slab(150,890,170,260,'#3d8fe4','YOU',40);slab(930,890,170,260,'#e4573d','SERVER',34);write2d('split into packets, joined again',540,1270,40,'#ffd23f')}],
 wifi:['HOW WI-FI WORKS',t=>{waves2d(230,900,t,0,'#41f0ff');waves2d(560,900,t+.5,Math.PI,'#ff4fa3');
   slab(180,900,170,300,'#3d8fe4','PHONE',36);slab(620,900,200,170,'#7b5cff','ROUTER',40);flow2d([[725,900],[900,900]],t,'#ffd23f',2,.8);slab(940,900,190,190,'#2f9e63','NET',44);
   write2d('radio waves',390,660,44,'#41f0ff');write2d('cable',820,800,38)}],
 battery:['PHONE BATTERY (IN USE)',t=>{slab(280,1000,300,400,'#4a4f6a','',0);slab(800,1000,300,400,'#8a5a35','',0);write2d('– GRAPHITE',280,830,38);write2d('+ CATHODE',800,830,38);
   wire2d([[540,800],[540,1200]],'#cfeaff',8);for(let i=0;i<6;i++){const [x,y]=along2d([[280,920+i%3*100],[800,920+i%3*100]],t*.22+i/6);pin(x,y,30,'#ffd23f','Li')}
   flow2d([[280,800],[280,600],[800,600],[800,800]],t,'#41f0ff',5,.25);slab(540,600,220,130,'#e4573d','PHONE',40);write2d('electrons through the circuit',540,500,36,'#41f0ff');write2d('lithium ions inside',540,1270,42,'#ffd23f')}],
 engine:['4-STROKE PETROL ENGINE',t=>{const i=step2d(t,4,1.4),k=(t%1.4)/1.4,down=i===0||i===2,y=down?760+k*230:990-k*230;
   ui.fillStyle=['#8fd3ff','#b9a3e8',k<.5?'#ff9f43':'#e4573d','#9a93a8'][i];ui.fillRect(330,640,420,y-640);
   wire2d([[325,640],[325,1180]],'#c9d1dc',22);wire2d([[755,640],[755,1180]],'#c9d1dc',22);wire2d([[325,630],[755,630]],'#c9d1dc',22);
   slab(540,y+55,400,110,'#7d879c','PISTON',38);const a=(i+k)*Math.PI-Math.PI/2,c=[540+Math.cos(a)*70,1190+Math.sin(a)*70];wire2d([[540,y+100],c],'#f2b33d',30);pin(540,1190,95,'#3b4050');pin(c[0],c[1],28,'#f2b33d');
   pin(400,610,34,i===0?'#57ff9a':'#555');pin(680,610,34,i===3?'#57ff9a':'#555');if(i===2&&k<.35)pin(540,665,45,'#fff3a8','✦');
   write2d(['1 SUCK: air + fuel in','2 SQUEEZE','3 BANG: spark','4 BLOW: smoke out'][i],540,530,56,'#ffd23f')}],
 rocket:['HOW A ROCKET FLIES',t=>{const bob=Math.sin(t*3)*12;slab(410,640+bob,170,200,'#3d8fe4','FUEL',40);slab(670,640+bob,170,200,'#57b894','OXYGEN',34);
   flow2d([[410,750+bob],[510,870+bob]],t,'#ffd23f',2,1.2);flow2d([[670,750+bob],[570,870+bob]],t,'#cfeaff',2,1.2);slab(540,920+bob,220,110,'#e4573d','BURN',46);
   ui.fillStyle='#9aa4b2';ui.beginPath();ui.moveTo(485,985+bob);ui.lineTo(595,985+bob);ui.lineTo(650,1080+bob);ui.lineTo(430,1080+bob);ui.fill();
   for(let i=0;i<26;i++){const k=(t*1.7+i/26)%1;pin(540+Math.sin(i*7)*130*k,1095+bob+k*190,32*(1-k)+6,['#fff3a8','#ff9f43','#e4573d'][i%3])}
   write2d('GAS DOWN ↓',850,1180,46,'#ff9f43');write2d('↑ ROCKET UP',220,900,46,'#ffd23f')}],
 camera:['HOW A CAMERA SEES',t=>{const tree=(x,y,s,flip)=>{ui.save();ui.translate(x,y);ui.scale(s,flip?-s:s);ui.fillStyle='#57b894';ui.beginPath();ui.moveTo(0,-110);ui.lineTo(70,40);ui.lineTo(-70,40);ui.fill();ui.fillStyle='#8a5a35';ui.fillRect(-16,40,32,70);ui.restore()};
   tree(170,800,1.2);flow2d([[170,670],[500,800],[850,920]],t,'#ffd23f',5,.5,11);flow2d([[170,930],[500,800],[850,680]],t,'#fff',5,.5,11);
   ui.fillStyle='rgba(143,211,255,.8)';ui.beginPath();ui.ellipse(500,800,36,170,0,0,7);ui.fill();slab(880,800,130,300,'#3b4050','',0);tree(880,800,.8,true);
   write2d('LENS',500,590,44);write2d('SENSOR',880,590,44);const n=Math.floor(t*14)%49;for(let i=0;i<=n;i++){const c=i%7,r=Math.floor(i/7);ui.fillStyle=Math.abs(c-3)<=r*.5&&r<5||(c===3&&r>=5)?(r<5?'#57b894':'#8a5a35'):'#8fd3ff';ui.fillRect(400+c*40,1010+r*40,37,37)}
   write2d('pixels → photo',840,1150,40,'#ffd23f')}],
 touchscreen:['HOW TOUCH WORKS',t=>{slab(540,930,640,660,'#23262f','',0);const p=[[2,2],[5,4],[3,6],[6,1]][step2d(t,4,1.5)],gx=i=>270+i*77,gy=i=>655+i*78;
   for(let i=0;i<8;i++){wire2d([[gx(i),640],[gx(i),1220]],i===p[0]?'#ffd23f':'#4b5585',8);wire2d([[255,gy(i)],[825,gy(i)]],i===p[1]?'#ffd23f':'#4b5585',8)}
   waves2d(gx(p[0]),gy(p[1]),t,-Math.PI/2,'#41f0ff');pin(gx(p[0]),gy(p[1]),48,'#f2b98c');write2d(`TOUCH AT COLUMN ${p[0]+1}, ROW ${p[1]+1}`,540,540,50,'#ffd23f')}],
 ai:['INSIDE A NEURAL NETWORK',t=>{const L=[[170,[700,890,1080]],[420,[640,800,980,1140]],[660,[640,800,980,1140]],[900,[890]]],wave=(t*.7)%1*4;
   L.slice(1).forEach(([x,ys],l)=>ys.forEach(y=>L[l][1].forEach(py=>wire2d([[L[l][0],py],[x,y]],Math.floor(wave)===l?'#ffd23f':'#4b5585',5))));
   L.forEach(([x,ys],l)=>ys.forEach(y=>pin(x,y,48,Math.floor(wave)>=l?['#3d8fe4','#7b5cff','#ef6f91','#57b894'][l]:'#4a4570')));
   write2d('INPUT',170,560,42);write2d('LAYERS',540,560,42);write2d('ANSWER',900,560,42);write2d(wave>3?'CAT!':'…',900,1010,52,'#ffd23f');write2d('🐱',170,1220,110)}],
 speaker:['HOW A SPEAKER WORKS',t=>{const k=Math.sin(t*16)*26;slab(190,900,190,330,'#4a4f6a','MAGNET',34);slab(360+k,900,120,190,'#f2b33d','COIL',32);
   ui.fillStyle='#e4573d';ui.strokeStyle=MINK;ui.lineWidth=8;ui.beginPath();ui.moveTo(420+k,830);ui.lineTo(620+k,660);ui.lineTo(620+k,1140);ui.lineTo(420+k,970);ui.closePath();ui.fill();ui.stroke();
   waves2d(660,900,t*1.6,0,'#41f0ff');flow2d([[190,1200],[360,1200],[360,1010]],t,'#ffd23f',3,.8);write2d('electric signal',420,1270,40,'#ffd23f');write2d('CONE shakes air',620,560,48);write2d('SOUND',920,660,48,'#41f0ff')}],
};
function mechanism(name,t){ // the whole board: background, title, diagram
  const g=ui.createLinearGradient(0,0,0,1920);g.addColorStop(0,'#1b1748');g.addColorStop(1,'#35255f');ui.fillStyle=g;ui.fillRect(0,0,1080,1920);
  ui.fillStyle='rgba(255,255,255,.07)';for(let x=0;x<1080;x+=90)ui.fillRect(x,0,3,1920);for(let y=0;y<1920;y+=90)ui.fillRect(0,y,1080,3);
  const [title,draw]=MECHS[name];write2d(title,540,190,62,'#fff');ui.save();const k=.7+.3*ease(t*2.5);ui.translate(540,890);ui.scale(k,k);ui.translate(-540,-890);draw(t);ui.restore()}

// Exploded view of a phone: opens layer by layer, spotlights one part, closes again. An illustration, not a real teardown.
function layer(y,kind,hi,alpha){ // one tilted layer of the phone, seen from above at an angle
  const w=330,d=150,sk=110,x=540;ui.globalAlpha=alpha;
  const face=(dy,fill)=>{ui.fillStyle=fill;ui.strokeStyle=hi?'#ffd23f':MINK;ui.lineWidth=hi?12:7;ui.beginPath();ui.moveTo(x-w/2+sk/2,y-d/2+dy);ui.lineTo(x+w/2+sk/2,y-d/2+dy);ui.lineTo(x+w/2-sk/2,y+d/2+dy);ui.lineTo(x-w/2-sk/2,y+d/2+dy);ui.closePath();ui.fill();ui.stroke()};
  face(18,'#0e0b1e');face(0,{screen:'#41c8ff',board:'#2f9e63',camera:'#565e7d',battery:'#e9a93a',back:'#7b8a5a'}[kind]);
  if(kind==='screen')for(let i=0;i<12;i++){ui.fillStyle=`hsl(${i*30},90%,65%)`;ui.fillRect(x-135+(i%6)*47-Math.floor(i/6)*30,y-48+Math.floor(i/6)*52,32,34)}
  if(kind==='board'){slab(x,y,110,86,'#23262f','CHIP',30);for(let i=0;i<5;i++){wire2d([[x-60,y-30+i*15],[x-150,y-30+i*15]],'#f5c542',6);wire2d([[x+60,y-30+i*15],[x+150,y-30+i*15]],'#f5c542',6)}}
  if(kind==='camera')for(let i=0;i<3;i++){pin(x-90+i*95,y,42,'#17122b');pin(x-90+i*95,y,22,'#41c8ff')}
  if(kind==='battery')write2d('BATTERY +  –',x,y,42,'#fff');
  if(kind==='back'){for(let r=62;r>18;r-=14){ui.strokeStyle='#f2b33d';ui.lineWidth=7;ui.beginPath();ui.ellipse(x,y,r*1.5,r*.8,0,0,7);ui.stroke()}}
  ui.globalAlpha=1}
const PARTS=[['screen','SCREEN'],['board','BRAIN (CHIP)'],['camera','CAMERAS'],['battery','BATTERY'],['back','BACK + SPEAKERS']];
function teardown(t,focus,open){
  const gap=30+140*open,names=[];ui.save();ui.translate(540,890);ui.scale(1.18,1.18);ui.translate(-540,-890);
  for(let i=PARTS.length-1;i>=0;i--){const [kind,name]=PARTS[i],y=890+(i-2)*gap,hi=focus===kind;
    layer(y,kind,hi,focus&&!hi?.35:1);
    if(open>.7&&(!focus||hi))names.push([name,hi?540:860,hi?y-108:y,hi?50:30,hi?'#ffd23f':'#fff',300])}
  for(const n of names)write2d(...n); // drawn last, so no layer covers a name
  ui.restore();
  write2d('illustration, not the real layout',540,1295,28,'#b9b4cf')}
const spot=(part,extra)=>['INSIDE THE PHONE',t=>{teardown(t,part,1);if(extra)extra(t)}];
Object.assign(MECHS,{
 phone:['INSIDE A SMARTPHONE',t=>{const c=t%8,open=c<6?ease(clamp(c/1.5)):1-ease(clamp((c-6)/1.5));teardown(t,c>2&&c<6?PARTS[Math.floor((c-2)/.8)%5][0]:'',open)}],
 p_open:['LET US OPEN IT UP',t=>teardown(t,'',ease(clamp((t-.2)/1.4)))],
 p_screen:spot('screen'), p_chip:spot('board'), p_battery:spot('battery',t=>flow2d([[180,1230],[180,1180],[330,1070]],t,'#57ff9a',3,.9)),
 p_camera:spot('camera',t=>{const P=[[190,560],[190,760],[370,860]];flow2d(P,t,'#fff3a8',4,.6,13);ui.fillStyle='#8fd3ff';ui.strokeStyle=MINK;ui.lineWidth=6;ui.beginPath();ui.moveTo(150,720);ui.lineTo(150,800);ui.lineTo(235,800);ui.closePath();ui.fill();ui.stroke();write2d('light',190,525,36);write2d('PRISM bends it',210,845,34,'#41f0ff')}),
 p_sound:spot('back',t=>{waves2d(330,1170,t,Math.PI,'#41f0ff');waves2d(750,1170,t+.4,0,'#41f0ff')}),
 p_close:['BACK TOGETHER',t=>teardown(t,'',1-ease(clamp((t-.3)/1.4)))],
});
