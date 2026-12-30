// The look of each video format: colours, characters, realistic actions, effects and on-screen game graphics.
const FORMAT=SPEC.format||'story';
const LOOK=({story:{hi:'#ffd23f',ink:'#17122b',bar:'rgba(18,14,34,.82)',boy:'#3d8fe4',girl:'#ef6f91'},
 guess:{hi:'#41f0ff',ink:'#14062e',bar:'rgba(46,16,101,.9)',boy:'#7b5cff',girl:'#ff4fa3'},
 versus:{hi:'#ffffff',ink:'#111111',bar:'rgba(10,10,14,.88)',boy:'#d1495b',girl:'#2f6fd6'},
 countdown:{hi:'#ffb627',ink:'#241503',bar:'rgba(48,30,6,.9)',boy:'#2f9e63',girl:'#f28c28'}})[FORMAT];
const FIRST=(key)=>SHOTS.findIndex(s=>s[key]);
const startOf=i=>SHOTS.slice(0,i).reduce((a,s)=>a+s.d,0);
// ---------- objects that behave like real things ----------
function reshape(from,x,z,sx,sy){const m=new Float32Array([sx,0,0,0,0,sy,0,0,0,0,sx,0,x*(1-sx),0,z*(1-sx),1]);
  for(let i=from;i<items.length;i++)items[i].pm=items[i].pm?mul(m,items[i].pm):m}
function dust(x,z,k){if(k<0||k>1)return;for(let i=0;i<18;i++){const q=i/18*6.283,r=.7+ease(k)*2.6;add(sphere(.3*(1-k)+.03),'#e9e2d4',[x+Math.cos(q)*r,.2+k*.5*rnd(i),z+Math.sin(q)*r*.6],[0,0,0],{flat:true})}}
function shock(x,z,k){if(k<0||k>1)return;for(let i=0;i<40;i++){const q=i/40*6.283,r=.5+ease(k)*4.5;box(.5*(1-k)+.05,.07,.18,'#ffffff',[x+Math.cos(q)*r,.08,z+Math.sin(q)*r*.7],[0,-q,0],{flat:true,glow:1})}}
function shards(x,y,z,k){if(k<0||k>1)return;for(let i=0;i<46;i++){const q=i*2.4,v=1-2*(i+.5)/46,r=Math.sqrt(1-v*v),d=ease(k)*(2.6+rnd(i)*2.4);
  box(.34*(1-k)+.04,.34*(1-k)+.04,.08,['#ffd23f','#ff4fa3','#41f0ff','#ffffff','#7b5cff'][i%5],[x+Math.cos(q)*r*d,y+v*d-k*k*2.5,z+Math.sin(q)*r*d*.6],[q+k*9,q*2+k*7,k*5],{flat:true,glow:.7})}}
function trail(x,y,z,t){for(let i=0;i<16;i++){const k=(t*2.2+i/16)%1;add(sphere(.12+k*.34),k<.3?'#ffd23f':k<.55?'#ff9f43':'#cfc9da',[x+Math.sin(i*9)*k*.7,Math.max(.1,y-k*2.6),z+Math.cos(i*7)*k*.5],[0,0,0],{flat:true})}}
function act(name,t,s,x,z,size){const fn=PROPS[name];if(!fn)return false;
  if(!['crash','roll','assemble','launch','slam','heartbeat'].includes(s.action))return false;
  const u=t/s.d;let y=0,dx=0,ry=Math.sin(t*1.3)*.12,sx=1,sy=1,rz=0,a=clamp((t-.3)/Math.max(.8,s.d*.6)),k=1,fx=null;
  if(s.action==='crash'){ // gravity, squash on landing, one smaller hop
    const q=t/.5;if(q<1){y=(1-q*q)*7;sy=1+.25*q;sx=1-.12*q}else{const d=t-.5,w=Math.exp(-d*7)*Math.cos(d*22);sy=1-.38*w;sx=1+.28*w;y=d<.45?Math.sin(d/.45*Math.PI)*.45:0;fx=()=>{dust(x,z,d/.7);shock(x,z,d/.5)}}}
  else if(s.action==='roll'){const q=1-Math.pow(1-clamp(t/.9),3);dx=-6*(1-q);ry=(1-q)*-6.28;rz=Math.sin(clamp(t-.9,0,9)*14)*.1*Math.exp(-(t-.9)*5);fx=()=>{if(q<1)dust(x+dx-.8,z,(t*3)%1)}}
  else if(s.action==='launch'){if(t<.55){const q=t/.55;sy=1-.3*Math.sin(q*Math.PI/2);sx=1+.2*q;dx=Math.sin(t*60)*.06*q}else{const d=t-.55;y=Math.min(2.2,d*d*5)+Math.sin(d*3)*.15;sy=1+.2*Math.exp(-d*3);fx=()=>{trail(x,y+.2,z,t);dust(x,z,d/.8)}}}
  else if(s.action==='slam'){const q=clamp(t/.35);k=3-2*q*q;if(t>.35){const d=t-.35,w=Math.exp(-d*9)*Math.cos(d*26);sx=1+.2*w;sy=1-.2*w;fx=()=>shock(x,z,d/.5)}}
  else if(s.action==='heartbeat'){const p=(t*1.4)%1;k=1+.16*Math.exp(-Math.pow((p-.1)*14,2))+.1*Math.exp(-Math.pow((p-.34)*14,2))}
  const from=items.length;
  place([x+dx,y,z],size*k*(s.action==='assemble'?1:Math.max(.01,pop(t*3+.4))),ry,()=>joint([0,0,0],[0,0,rz],()=>fn(t,a)));
  if(s.action==='assemble'){const n=items.length-from;for(let i=from;i<items.length;i++){const it=items[i],j=i-from,q=1-Math.pow(1-clamp((t-.15-j/n*.7)/.55),3),m=1-q;
      it.p=[it.p[0]+(rnd(j+1)-.5)*9*m,it.p[1]+(rnd(j+2))*6*m,it.p[2]+(rnd(j+3)-.5)*6*m];it.r=[it.r[0]+m*5*rnd(j),it.r[1]+m*4,it.r[2]]}
    fx=()=>{if(t>1.3)shock(x,z,(t-1.3)/.5)}}
  if(sx!==1||sy!==1)reshape(from,x+dx,z,sx,sy);
  if(fx)fx();return true}
// ---------- on-screen graphics ----------
function badge(text,x,y,color,size,k=1,tilt=0){if(k<=0)return;ui.save();ui.font=`900 ${size}px sans-serif`;ui.textAlign='center';ui.textBaseline='middle';
  const w=Math.min(960,ui.measureText(text).width+size);ui.translate(x,y);ui.rotate(tilt);ui.scale(k,k);ui.lineWidth=10;ui.strokeStyle=LOOK.ink;ui.fillStyle=color;
  ui.beginPath();ui.roundRect(-w/2,-size*.82,w,size*1.64,size*.45);ui.fill();ui.stroke();ui.fillStyle='#fff';ui.lineJoin='round';ui.lineWidth=size*.16;ui.strokeText(text,0,size*.06,w-40);ui.fillText(text,0,size*.06,w-40);ui.restore()}
function rays(x,y,time,color){ui.save();ui.translate(x,y);ui.rotate(time*.5);ui.fillStyle=color;for(let i=0;i<14;i++){ui.rotate(6.283/14);ui.beginPath();ui.moveTo(0,0);ui.lineTo(1300,-90);ui.lineTo(1300,90);ui.fill()}ui.restore()}
function speedLines(t,d){if(t>d)return;ui.save();ui.strokeStyle=`rgba(255,255,255,${.8*(1-t/d)})`;for(let i=0;i<60;i++){const q=i*2.4,r=520+rnd(i)*220;ui.lineWidth=2+rnd(i+1)*7;ui.beginPath();ui.moveTo(540+Math.cos(q)*r,960+Math.sin(q)*r*1.6);ui.lineTo(540+Math.cos(q)*1500,960+Math.sin(q)*2200);ui.stroke()}ui.restore()}
function glitch(t){if(t>.2)return;for(let i=0;i<12;i++){const y=rnd(i+Math.floor(t*30))*1860,h=20+rnd(i+3)*90,dx=(rnd(i+7+Math.floor(t*24))-.5)*220*(1-t/.2);ui.drawImage(out,0,y,1080,h,dx,y,1080,h)}}
function confetti(t){for(let i=0;i<110;i++){const k=t*(.5+rnd(i)*.5)-rnd(i+1)*.3;if(k<0||k>1.4)continue;ui.save();ui.translate(rnd(i+2)*1080+Math.sin(k*8+i)*40,-40+k*1500);ui.rotate(k*9+i);ui.fillStyle=`hsl(${i*47},90%,60%)`;ui.fillRect(-9,-16,18,32*Math.abs(Math.cos(k*12+i)));ui.restore()}}
function versusBar(n,t){const score={a:0,b:0};for(let i=0;i<=n;i++)if(SHOTS[i].point&&(i<n||t>.45))score[SHOTS[i].point]++;
  const names=SPEC.sides||['A','B'],hit=SHOTS[n].point;
  [['a',0,'#d1495b'],['b',540,'#2f6fd6']].forEach(([key,x,color])=>{const boost=hit===key&&t>.45?1+.1*Math.exp(-(t-.45)*5):1;
    ui.save();ui.translate(x+270,170);ui.scale(boost,boost);ui.fillStyle=color;ui.strokeStyle=LOOK.ink;ui.lineWidth=10;ui.beginPath();ui.roundRect(-255,-90,510,210,32);ui.fill();ui.stroke();
    ui.fillStyle='#fff';ui.textAlign='center';ui.textBaseline='middle';ui.font='900 60px sans-serif';ui.fillText(names[key==='a'?0:1].toUpperCase(),0,-30,470);
    ui.font='900 96px sans-serif';ui.fillText(score[key],0,62);ui.restore()});
  badge('VS',540,185,'#f2b33d',56,pop(t*3+(n?1:0)));
  if(hit&&t>.45){badge('+1',hit==='a'?270:810,430,hit==='a'?'#d1495b':'#2f6fd6',84,pop((t-.45)*3),-.08);burst(t+.05,hit==='a'?270:810,430)}
  if(n===SHOTS.length-1&&t>.3){const w=score.a===score.b?'IT\'S A TIE!':names[score.a>score.b?0:1].toUpperCase()+' WINS!';badge(w,540,520,'#f2b33d',70,pop((t-.3)*2.5));confetti(t-.3)}}
function countdownBoard(n,t,s){const top=Math.max(...SHOTS.map(x=>x.rank||0));
  for(let r=1;r<=top;r++){const i=SHOTS.findIndex(x=>x.rank===r),seen=i>=0&&i<=n,y=150+(r-1)*104;
    ui.fillStyle=s.rank===r?'#ffb627':seen?'rgba(255,255,255,.9)':'rgba(0,0,0,.45)';ui.beginPath();ui.roundRect(34,y-44,seen?360:110,88,24);ui.fill();
    ui.fillStyle=seen?LOOK.ink:'#fff';ui.textAlign='left';ui.textBaseline='middle';ui.font='900 52px sans-serif';ui.fillText('#'+r,58,y+2);
    if(seen){ui.font='800 38px sans-serif';ui.fillText((SHOTS[i].name||SHOTS[i].label).replace(/^#\d+\s*/,''),150,y+2,225)}}
  const first=s.rank&&(n===0||SHOTS[n-1].rank!==s.rank);
  if(first&&t<1.1){const k=clamp(t/.25),z=3-2*ease(k);ui.save();ui.globalAlpha=t>.85?1-(t-.85)*4:1;ui.translate(540,800);ui.scale(z,z);ui.textAlign='center';ui.textBaseline='middle';ui.font='900 420px sans-serif';
    ui.lineJoin='round';ui.lineWidth=34;ui.strokeStyle=LOOK.ink;ui.strokeText('#'+s.rank,0,0);ui.fillStyle='#ffb627';ui.fillText('#'+s.rank,0,0);ui.restore();burst(t+.25,540,800)}}
function guessBoard(n,t,s,time){const r=FIRST('reveal'),shown=r>=0&&n>=r;
  badge(shown?'ANSWER: '+(SPEC.answer||'').toUpperCase():'GUESS IT!',540,190,shown?'#1fae6b':'#7b5cff',shown?64:76,shown&&n===r?pop(t*2.5):1,shown?0:Math.sin(time*3)*.02);
  if(!shown){let k=0;for(let i=0;i<=n;i++)if(SHOTS[i].clue){k++;badge('CLUE '+k+': '+SHOTS[i].label,540,330+(k-1)*110,['#ff4fa3','#3d8fe4','#f28c28'][(k-1)%3],48,i===n?pop(t*3):1)}}
  if(s.countdown){const c=3-Math.floor(clamp((t/s.d-.3)/.7,0,.999)*3);if(t/s.d>.3){const p=((t/s.d-.3)/.7*3)%1;
    ui.save();ui.translate(540,830);ui.lineWidth=34;ui.strokeStyle='rgba(0,0,0,.5)';ui.beginPath();ui.arc(0,0,190,0,6.283);ui.stroke();ui.strokeStyle='#41f0ff';ui.beginPath();ui.arc(0,0,190,-1.571,-1.571+6.283*(1-p));ui.stroke();
    ui.scale(1.4-.4*ease(p*3),1.4-.4*ease(p*3));ui.fillStyle='#fff';ui.textAlign='center';ui.textBaseline='middle';ui.font='900 230px sans-serif';ui.fillText(c,0,12);ui.restore()}}
  if(n===r){if(t<.25){ui.fillStyle=`rgba(255,255,255,${1-t*4})`;ui.fillRect(0,0,1080,1920)}confetti(t)}}
function hud(n,t,s,time){
  if(FORMAT==='versus')versusBar(n,t);else if(FORMAT==='countdown')countdownBoard(n,t,s);else if(FORMAT==='guess')guessBoard(n,t,s,time);
  if(FORMAT!=='story'){if(s.action==='crash'&&t>.5)speedLines(t-.5,.3);if(n>0&&FORMAT==='versus')glitch(t)}}
