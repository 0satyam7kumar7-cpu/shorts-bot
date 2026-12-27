// Plays a video plan: SPEC = {theme, shots:[{d, caption, key, prop, prop2, action, label, label2}]}
const clampd=v=>Math.max(0,Math.min(1,v));
const THEMES=[['#6fa8d6','#dcebd3','#d9b98a'],['#8b7fd6','#e8e0f5','#c7b4e8'],['#4fb89a','#fbeed3','#e8c590'],['#e08b6d','#dff0f5','#a9cfe0'],['#4c5a8a','#2f3658','#465079']];
THEME=THEMES[SPEC.theme%THEMES.length];
const SHOTS=SPEC.shots, TOTAL=SHOTS.reduce((a,s)=>a+s.d,0);
const CAMS=[[[3.6,3.8,9],[-2.4,3.2,8]],[[-3,4.6,8.6],[1.2,3,8.4]],[[0,6.6,8],[0,3,9]],[[2.4,2.4,9.6],[-.6,3.6,7.4]]];
function object(name,t,s,x,size){const fn=PROPS[name]||PROPS.mystery, u=t/s.d;
  let y=0,ry=0,k=1,dx=0,a=clampd((t-.35)/Math.max(.8,s.d*.65));
  if(s.action==='drop'){const q=clampd(t/.55);y=(1-q*q)*5+(t>.55?Math.abs(Math.sin((t-.55)*9))*.5*Math.exp(-(t-.55)*5):0)}
  else if(s.action==='spin')ry=ease(u)*Math.PI*2;
  else if(s.action==='bounce')y=Math.abs(Math.sin(t*5))*.6;
  else if(s.action==='grow')k=.45+.7*ease(u);
  else if(s.action==='shake')dx=Math.sin(t*38)*.09;
  else if(s.action==='fly')y=ease(u)*1.6+Math.sin(t*3)*.15;
  k*=Math.max(.01,pop(t*2.8));
  place([x+dx,y,0],size*k,ry+Math.sin(t*1.3)*.12,()=>fn(t,a))}
function scene(s,t){workshop();
  const two=s.prop2&&s.prop2!==s.prop;
  if(two){object(s.prop,t,s,-1.25,.62);object(s.prop2,Math.max(0,t-.5),s,1.25,t>.5?.62:0)}
  else object(s.prop,t,s,0,1);
  const k=pop((t-.7)*3);
  if(k>0&&s.label)label(s.label,two?-1.25:0,.5,two?1.5:2.3,(two?1.7:2.1)*k,'#7b5cff',-.6);
  if(k>0&&two&&s.label2)label(s.label2,1.25,.5,1.5,1.7*k,'#e4573d',-.6);
  for(let i=0;i<14;i++){const q=i*2.4+t*.5;box(.1,.1,.1,COLORS[i%5],[Math.cos(q)*3.6,.8+((i*.7+t*.4)%4),Math.sin(q)*2-1],[t+i,t*2,0],{flat:true,glow:.6})}
}
function caption(s,t){
  const words=s.caption.split(/\s+/),n=Math.ceil(words.length/3),each=s.d/n,i=Math.min(n-1,Math.floor(t/each));
  const parts=words.slice(i*3,i*3+3),clean=w=>w.toLowerCase().replace(/[^a-z0-9]/g,'');
  let key=parts.findIndex(w=>clean(s.key||'').includes(clean(w))&&clean(w).length>2);
  if(key<0)key=parts.reduce((b,w,j)=>w.length>parts[b].length?j:b,0);
  ui.font='bold 68px sans-serif';ui.textBaseline='middle';ui.textAlign='left';
  const gap=20,width=parts.reduce((a,w)=>a+ui.measureText(w).width+gap,-gap),age=t-i*each;
  const z=Math.min(1,940/width)*(1+.14*Math.max(0,1-age*7));ui.save();ui.translate(540,280);ui.scale(z,z);let x=-width/2;
  parts.forEach((w,j)=>{const m=ui.measureText(w).width;
    if(j===key){ui.fillStyle='#ffd23f';ui.beginPath();ui.roundRect(x-12,-52,m+24,104,14);ui.fill();ui.fillStyle='#1c1730';ui.fillText(w,x,4)}
    else{ui.lineWidth=12;ui.strokeStyle='#1c1730';ui.lineJoin='round';ui.strokeText(w,x,4);ui.fillStyle='#fff';ui.fillText(w,x,4)}
    x+=m+gap});ui.restore();
}
function frameAt(time){
  let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n],k=ease(t/s.d)*.6+t/s.d*.4,c=CAMS[n%CAMS.length];
  items=[];scene(s,t);
  const whip=n>0?Math.max(0,1-t/.28):0, look=[0,1.7,0];
  const cam=mix(look,mix(c[0],c[1],k),1.3);cam[0]+=whip*whip*7;
  render(cam,look,.76);
  ui.filter=whip>.05?`blur(${whip*14}px)`:'none';ui.drawImage(glc,0,0);ui.filter='none';
  const g=ui.createLinearGradient(0,0,0,520);g.addColorStop(0,'rgba(10,8,25,.75)');g.addColorStop(1,'rgba(10,8,25,0)');ui.fillStyle=g;ui.fillRect(0,0,1080,520);
  caption(s,t);
  ui.fillStyle='#ffd23f';ui.fillRect(0,0,1080*time/TOTAL,12);
}
