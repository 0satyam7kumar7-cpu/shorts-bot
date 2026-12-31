// Player for the long 16:9 videos: real footage full screen, or two presenters on a 3D set, with chapter cards.
let CLIP=null;
const THEMES=[['#6fa8d6','#dcebd3','#d9b98a'],['#8b7fd6','#e8e0f5','#c7b4e8'],['#4fb89a','#fbeed3','#e8c590'],['#e08b6d','#dff0f5','#a9cfe0']];
const SHOTS=SPEC.shots, TOTAL=SHOTS.reduce((a,s)=>a+s.d,0), VARIANT=0;
const CAMS={wide:[[-2,3.4,13],[2,3,11.5]],push:[[1,3.6,13],[0,2.8,9.8]],orbit:[[7,4,9.5],[-6,4.2,10]],track:[[-4,3,11.5],[4,3,11.5]],drone:[[5,16,22],[.5,4,12]]};
function rows(text,max){const out=[''];for(const w of text.split(/\s+/)){const c=out[out.length-1],n=c?c+' '+w:w;if(c&&ui.measureText(n).width>max)out.push(w);else out[out.length-1]=n}return out}
function panel(x,y,w,h,color,r=26){ui.fillStyle=color;ui.beginPath();ui.roundRect(x,y,w,h,r);ui.fill()}
function text(t,x,y,size,color,max,align='center'){ui.font=`900 ${size}px sans-serif`;ui.textAlign=align;ui.textBaseline='middle';ui.lineJoin='round';ui.lineWidth=size*.18;ui.strokeStyle='#17122b';ui.strokeText(t,x,y,max);ui.fillStyle=color;ui.fillText(t,x,y,max)}
function subtitle(s,t){ // at most two lines at the bottom, the word being spoken lit up
  ui.font='800 52px sans-serif';const all=s.caption.split(/\s+/),per=8,at=Math.min(all.length-1,Math.floor(clamp(t/(s.d*.92))*all.length)),start=Math.floor(at/per)*per,words=all.slice(start,start+per);
  const lines=[[]];let w=0;for(const word of words){const m=ui.measureText(word).width+18;if(w+m>1400&&w){lines.push([]);w=0}lines[lines.length-1].push(word);w+=m}
  let k=start;lines.forEach((line,i)=>{const width=line.reduce((a,x)=>a+ui.measureText(x).width+18,-18),y=985-(lines.length-1-i)*74;panel(960-width/2-28,y-38,width+56,76,'rgba(14,10,28,.82)',18);
    let x=960-width/2;ui.textAlign='left';ui.textBaseline='middle';for(const word of line){const m=ui.measureText(word).width;ui.fillStyle=k===at?'#ffd23f':'#fff';ui.fillText(word,x,y+3);x+=m+18;k++}})}
function set3d(s,n,t,time){items=[];(ENVS[s.env]||ENVS.city)(time);
  const level=s.levels[Math.min(s.levels.length-1,Math.floor(t*12))]||0;
  for(const [who,x,face] of [['boy',-3.3,.45],['girl',3.3,-.45]]){const talking=s.who===who;person(x,.8,{girl:who==='girl',action:talking?(s.move||'talk'):'think',talk:talking?level:0,face},time)}
  if(PROPS[s.prop]){const k=pop(t*2.5),y=Math.abs(Math.sin(t*1.8))*.15;place([0,y,0],.95*Math.max(.01,k),Math.sin(t*.8)*.35,()=>PROPS[s.prop](t,clamp((t-.3)/Math.max(.8,s.d*.6))))}
  const c=CAMS[s.camera]||CAMS.push,k=ease(t/s.d)*.6+t/s.d*.4,cam=mix(c[0],c[1],k);render(cam,[0,2.1,0],.62);ui.drawImage(glc,0,0)}
function frameAt(time){
  let n=0,t=time;while(n<SHOTS.length-1&&t>=SHOTS[n].d){t-=SHOTS[n].d;n++}
  const s=SHOTS[n];
  if(CLIP){const z=1.03+.07*(t/s.d);ui.drawImage(CLIP,960-960*z,540-540*z,1920*z,1080*z);const v=ui.createLinearGradient(0,700,0,1080);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.6)');ui.fillStyle=v;ui.fillRect(0,700,1920,380);
    ui.font='700 24px sans-serif';ui.textAlign='right';ui.textBaseline='middle';ui.fillStyle='rgba(255,255,255,.75)';ui.fillText('STOCK FOOTAGE',1895,32)}
  else set3d(s,n,t,time);
  if(n>0&&t<.16){ui.fillStyle=`rgba(255,255,255,${.55*(1-t/.16)})`;ui.fillRect(0,0,1920,1080)}
  if(s.chapter_start&&t<2.6){const k=pop(t*2.2),out=t>2.2?1-(t-2.2)/.4:1;ui.save();ui.globalAlpha=out;ui.translate(960,330);ui.scale(k,k);panel(-640,-120,1280,240,'rgba(62,28,140,.93)',40);text(s.number?'CHAPTER '+s.number:'',0,-60,44,'#ffd23f',1100);text(s.chapter,0,28,104,'#fff',1180);ui.restore()}
  else if(s.chapter){ui.font='900 38px sans-serif';const w=ui.measureText(s.chapter).width+56;panel(32,32,w,68,'rgba(62,28,140,.9)',20);ui.textAlign='left';ui.textBaseline='middle';ui.fillStyle='#fff';ui.fillText(s.chapter,60,68)}
  if(s.label&&!(s.chapter_start&&t<2.6)){const k=pop((t-.4)*3);if(k>0){ui.save();ui.translate(1480,200);ui.rotate(-.04);ui.scale(k,k);ui.font='900 84px sans-serif';const w=Math.min(800,ui.measureText(s.label).width+90);panel(-w/2,-76,w,152,'#e4572e',30);text(s.label,0,5,84,'#fff',w-60);ui.restore()}}
  if(s.thumb){ui.fillStyle='rgba(10,5,30,.35)';ui.fillRect(0,0,1920,1080);const l=s.lines||['2027','BIG YEAR!'];text(l[0],960,360,460,'#ffd23f',1700);panel(90,620,1740,220,'#e4572e',40);text(l[1],960,732,150,'#fff',1660);return}
  subtitle(s,t);ui.fillStyle='#ffd23f';ui.fillRect(0,0,1920*time/TOTAL,9)}
