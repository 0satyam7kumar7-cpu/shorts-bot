// Sample: "How a GPU works". Each shot has captions, a camera move and an animated scene.
const SHOTS=[
 {d:3.6,far:1.45,say:[['Yeh aapke phone aur PC ka',''],['graphics ka ASLI hero','ASLI']],cam:[[4.6,4.2,8.2],[-2.6,3.4,7.6]],look:[[0,1.1,0],[0,1.3,0]],
  scene(t){workshop();gpuCard((t-1.1)/1.2,t*9);if(t>2.1)label('GPU',0,.55,2.3,1.7*pop((t-2.1)*3),'#7b5cff',-.6)}},
 {d:3.8,far:1.55,say:[['CPU: ek SMART worker','SMART'],['ek-ek karke kaam','ek-ek']],cam:[[-2.2,3.6,9],[1.6,3,8]],look:[[0,1.4,0],[.3,1.3,0]],
  scene(t){workshop();robot(-1.7,0,.4,1.7,'#3d8fe4',t,true);label('CPU',-1.7,3.6,.4,1.8,'#3d8fe4');
   for(let i=0;i<5;i++){const k=clamp((t-i*.7)/.7);const done=k>=1;
     box(.55,.55,.55,done?'#57b894':'#f2b33d',mix([2.6,.3+i*.58,-.6],[.1+i*.62,.3,1.6],ease(k)).map((v,n)=>n==1?v+Math.sin(k*Math.PI)*2:v),[0,k*3,0])}}},
 {d:3.8,far:1.3,say:[['GPU: HAZAARON chhote workers','HAZAARON'],['sab EK SAATH','EK']],cam:[[1.5,7.8,8.5],[-1.2,5.2,7.2]],look:[[0,.3,0],[0,.6,-.3]],
  scene(t){workshop();label('GPU',0,2.5,-2.9,2.6,'#7b5cff');
   for(let i=0;i<14;i++)for(let j=0;j<9;j++){const k=pop((t-(i+j)*.025)*3);if(k<=0)continue;
     const jump=t>1.9?Math.abs(Math.sin((t-1.9)*6))*.45:0;
     robot((i-6.5)*.5,jump*k,(j-4)*.55,.3*k,['#7b5cff','#ef6f91','#57b894','#f2b33d'][(i+j)%4],t,true)}}},
 {d:4.4,far:1.35,say:[['Isliye lakhon PIXEL','PIXEL'],['pal bhar mein RANG jaate hain','RANG']],cam:[[-3.4,4,10.5],[1.2,3.4,9.2]],look:[[0,3.3,-1],[0,3.3,-1]],
  scene(t){workshop();screen(0,3.5,-1.6,(i,j)=>t<.7?0:ease((t-.7-((i*7+j*13)%11)*.035)*2.6));
   for(let i=0;i<7;i++)robot(-3+i,0,1.5,.55,['#7b5cff','#ef6f91','#57b894','#f2b33d'][i%4],t+i,t<2.2)}},
];
const TOTAL=SHOTS.reduce((a,s)=>a+s.d,0);

function caption(words,key,age){
  ui.font='bold 66px sans-serif';ui.textBaseline='middle';
  const parts=words.split(' '),gap=18,width=parts.reduce((a,w)=>a+ui.measureText(w).width+gap,-gap);
  const k=Math.min(1,940/width);ui.save();ui.translate(540,270);ui.scale(k*(1+.12*Math.max(0,1-age*7)),k*(1+.12*Math.max(0,1-age*7)));
  let x=-width/2;for(const w of parts){const m=ui.measureText(w).width;
    if(w===key){ui.fillStyle='#ffd23f';ui.beginPath();ui.roundRect(x-12,-50,m+24,100,14);ui.fill();ui.fillStyle='#1c1730';ui.fillText(w,x,4)}
    else{ui.lineWidth=12;ui.strokeStyle='#1c1730';ui.lineJoin='round';ui.strokeText(w,x,4);ui.fillStyle='#fff';ui.fillText(w,x,4)}
    x+=m+gap}ui.restore();
}
function frameAt(time){
  let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n],k=ease(t/s.d)*.6+t/s.d*.4;
  items=[];s.scene(t);
  const whip=Math.max(0,1-t/.28)*(n>0?1:0);      // camera swoops in at each new scene
  const look=mix(s.look[0],s.look[1],k),cam=mix(look,mix(s.cam[0],s.cam[1],k),s.far);cam[0]+=whip*whip*7;
  render(cam,look,.76);
  ui.filter=whip>.05?`blur(${whip*14}px)`:'none';ui.drawImage(glc,0,0);ui.filter='none';
  const g=ui.createLinearGradient(0,0,0,520);g.addColorStop(0,'rgba(10,8,25,.75)');g.addColorStop(1,'rgba(10,8,25,0)');ui.fillStyle=g;ui.fillRect(0,0,1080,520);
  const half=s.d/2,i=t<half?0:1;caption(s.say[i][0],s.say[i][1],t-i*half);
}
