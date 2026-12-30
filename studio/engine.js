// Small toon-shaded 3D engine (WebGL2): rounded solids, outlines, soft shadows, text cards.
const WIDE = typeof SPEC !== 'undefined' && !!SPEC.wide, W = WIDE ? 1920 : 1080, H = WIDE ? 1080 : 1920;
const out = document.getElementById('out'), ui = out.getContext('2d');
const glc = document.createElement('canvas'); glc.width = W; glc.height = H;
const gl = glc.getContext('webgl2', {antialias: true, preserveDrawingBuffer: true});

// ---------- maths ----------
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]], dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l)};
function mul(a,b){const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++){let s=0;for(let k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s}return o}
function persp(f,a,n,fa){const t=1/Math.tan(f/2);return new Float32Array([t/a,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0])}
function ortho(s,n,f){return new Float32Array([1/s,0,0,0,0,1/s,0,0,0,0,-2/(f-n),0,0,0,-(f+n)/(f-n),1])}
function lookAt(e,c){const z=norm(sub(e,c)),x=norm(cross([0,1,0],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,e),-dot(y,e),-dot(z,e),1])}
function model(p,r){const [cx,sx]=[Math.cos(r[0]),Math.sin(r[0])],[cy,sy]=[Math.cos(r[1]),Math.sin(r[1])],[cz,sz]=[Math.cos(r[2]),Math.sin(r[2])];
  const X=new Float32Array([1,0,0,0,0,cx,sx,0,0,-sx,cx,0,0,0,0,1]),Y=new Float32Array([cy,0,-sy,0,0,1,0,0,sy,0,cy,0,0,0,0,1]),Z=new Float32Array([cz,sz,0,0,-sz,cz,0,0,0,0,1,0,0,0,0,1]);
  const m=mul(Y,mul(X,Z));m[12]=p[0];m[13]=p[1];m[14]=p[2];return m}

// ---------- meshes ----------
function mesh(pos,nor,uv,idx){const v=gl.createVertexArray();gl.bindVertexArray(v);
  [[pos,3],[nor,3],[uv,2]].forEach(([d,n],i)=>{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(d),gl.STATIC_DRAW);gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,0,0)});
  const e=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,e);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(idx),gl.STATIC_DRAW);return {v,n:idx.length}}
const cache={};
function rbox(w,h,d,r){const k=['b',w,h,d,r].join();if(cache[k])return cache[k];
  r=Math.min(r,w/2,h/2,d/2);const P=[],N=[],U=[],I=[],S=8,half=[w/2,h/2,d/2];
  // each face: normal axis a, in-plane axes u,v
  [[0,2,1,1],[0,2,1,-1],[1,0,2,1],[1,0,2,-1],[2,0,1,1],[2,0,1,-1]].forEach(([a,u,v,s])=>{
    const base=P.length/3;
    const coords=ax=>{const L=half[ax],c=[];for(let i=0;i<=S/2;i++)c.push(-L+r*i/(S/2));for(let i=0;i<=S/2;i++)c.push(L-r+r*i/(S/2));return c};
    const cu=coords(u),cv=coords(v);
    for(const y of cv)for(const x of cu){const p=[0,0,0];p[a]=s*half[a];p[u]=x;p[v]=y;
      const q=p.map((t,i)=>Math.max(-half[i]+r,Math.min(half[i]-r,t)));let n=norm(sub(p,q));
      P.push(q[0]+n[0]*r,q[1]+n[1]*r,q[2]+n[2]*r);N.push(...n);U.push(x/(2*half[u])+.5,y/(2*half[v])+.5)}
    const n=cu.length;for(let j=0;j<cv.length-1;j++)for(let i=0;i<n-1;i++){const A=base+j*n+i,B=A+1,C=A+n,D=C+1;
      const p=i=>P.slice(i*3,i*3+3),face=cross(sub(p(B),p(A)),sub(p(D),p(A))),nn=[0,0,0];nn[a]=s;
      if(dot(face,nn)>=0)I.push(A,B,D,A,D,C);else I.push(A,D,B,A,C,D)}});
  return cache[k]=mesh(P,N,U,I)}
function cyl(rt,rb,h,seg=32){const k=['c',rt,rb,h].join();if(cache[k])return cache[k];const P=[],N=[],U=[],I=[];
  for(let i=0;i<=seg;i++){const a=i/seg*Math.PI*2,c=Math.cos(a),s=Math.sin(a),n=norm([c,(rb-rt)/h,s]);
    P.push(c*rb,-h/2,s*rb,c*rt,h/2,s*rt);N.push(...n,...n);U.push(i/seg,0,i/seg,1)}
  for(let i=0;i<seg;i++){const a=i*2;I.push(a,a+1,a+3,a,a+3,a+2)}
  for(const [y,r,ny] of [[h/2,rt,1],[-h/2,rb,-1]]){const c=P.length/3;P.push(0,y,0);N.push(0,ny,0);U.push(.5,.5);
    for(let i=0;i<=seg;i++){const a=i/seg*Math.PI*2;P.push(Math.cos(a)*r,y,Math.sin(a)*r);N.push(0,ny,0);U.push(.5,.5)}
    for(let i=0;i<seg;i++)ny>0?I.push(c,c+i+2,c+i+1):I.push(c,c+i+1,c+i+2)}
  return cache[k]=mesh(P,N,U,I)}
function sphere(r){const k='s'+r;if(cache[k])return cache[k];const P=[],N=[],U=[],I=[],A=32,B=20;
  for(let j=0;j<=B;j++){const t=j/B*Math.PI;for(let i=0;i<=A;i++){const p=i/A*Math.PI*2,n=[Math.sin(t)*Math.cos(p),Math.cos(t),Math.sin(t)*Math.sin(p)];P.push(n[0]*r,n[1]*r,n[2]*r);N.push(...n);U.push(i/A,1-j/B)}}
  for(let j=0;j<B;j++)for(let i=0;i<A;i++){const a=j*(A+1)+i,b=a+A+1;I.push(a,a+1,b+1,a,b+1,b)}
  return cache[k]=mesh(P,N,U,I)}

// ---------- shaders ----------
function prog(vs,fs){const p=gl.createProgram();for(const [t,s] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const h=gl.createShader(t);gl.shaderSource(h,'#version 300 es\nprecision highp float;\n'+s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(h);gl.attachShader(p,h)}gl.linkProgram(p);return p}
const VS=`layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in vec2 uv;uniform mat4 M,VP,L;uniform float grow;
out vec3 vn,wp;out vec2 vu;out vec4 sp;void main(){vec4 w=M*vec4(p,1.);vn=mat3(M)*n;w.xyz+=normalize(vn)*grow;wp=w.xyz;vu=uv;sp=L*w;gl_Position=VP*w;}`;
const main=prog(VS,`in vec3 vn,wp;in vec2 vu;in vec4 sp;uniform vec3 col,eye;uniform int mode;uniform float glow;uniform sampler2D shadow,tex;out vec4 o;
void main(){vec3 c=col;if(mode==1){vec4 t=texture(tex,vec2(vu.x,1.-vu.y));c=mix(col,t.rgb,t.a);} 
 if(mode==2){vec2 g=abs(fract(wp.xz*1.6)-.5);c=mix(col,col*1.22,step(.47,max(g.x,g.y)));}
 vec3 n=normalize(vn),l=normalize(vec3(.5,.9,.6));vec3 q=sp.xyz/sp.w*.5+.5;float lit=0.;
 for(int x=-2;x<=1;x++)for(int y=-1;y<=1;y++){float d=texture(shadow,q.xy+vec2(x,y)/1100.).r;lit+=(q.z-.004<d||q.x<0.||q.x>1.||q.y<0.||q.y>1.)?1.:0.;}lit/=9.;
 float k=smoothstep(.02,.1,dot(n,l))*lit;float k2=smoothstep(.6,.68,dot(n,l))*lit;
 vec3 r=c*mix(vec3(.60,.58,.72),vec3(1.),k)+c*k2*.12;r+=pow(1.-max(dot(n,normalize(eye-wp)),0.),3.)*.14;
 o=vec4(mix(r,c*1.15,glow),1.);}`);
const line=prog(VS,`out vec4 o;void main(){o=vec4(.11,.09,.16,1.);}`);
const depth=prog(VS,`out vec4 o;void main(){o=vec4(1.);}`);
const U=(p,n)=>gl.getUniformLocation(p,n);

const SH=2048,shTex=gl.createTexture(),fbo=gl.createFramebuffer();
gl.bindTexture(gl.TEXTURE_2D,shTex);gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,SH,SH,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
for(const [a,b] of [[gl.TEXTURE_MIN_FILTER,gl.NEAREST],[gl.TEXTURE_MAG_FILTER,gl.NEAREST],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,a,b);
gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shTex,0);

// ---------- scene ----------
let items=[], SKY=[.7,.84,.8];
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
const add=(m,color,p,r=[0,0,0],o={})=>items.push({m,col:hex(color),p,r,...o});
const box=(w,h,d,c,p,r,o={})=>add(rbox(w,h,d,o.round??Math.min(w,h,d)*.18),c,p,r,o);
const textures={};
function card(key,w,h,draw){if(!textures[key]){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=gl.createTexture();gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);gl.generateMipmap(gl.TEXTURE_2D);textures[key]=t}return textures[key]}

function render(cam,target,fov){
  const L=mul(ortho(13,1,60),lookAt([target[0]+9,target[1]+17,target[2]+11],target));
  const VP=mul(persp(fov,W/H,.2,260),lookAt(cam,target));
  const pass=(p,vp,grow,front)=>{gl.useProgram(p);gl.uniformMatrix4fv(U(p,'VP'),false,vp);gl.uniformMatrix4fv(U(p,'L'),false,L);
    for(const it of items){if(grow&&it.flat)continue;gl.uniform1f(U(p,'grow'),grow);gl.uniformMatrix4fv(U(p,'M'),false,it.pm?mul(it.pm,model(it.p,it.r)):model(it.p,it.r));
      if(p===main){gl.uniform3fv(U(p,'col'),it.col);gl.uniform1i(U(p,'mode'),it.tex?1:it.grid?2:0);gl.uniform1f(U(p,'glow'),it.glow||0);
        if(it.tex){gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,it.tex)}}
      gl.bindVertexArray(it.m.v);gl.drawElements(gl.TRIANGLES,it.m.n,gl.UNSIGNED_INT,0)}};
  gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,SH,SH);gl.clear(gl.DEPTH_BUFFER_BIT);gl.cullFace(gl.BACK);pass(depth,L,0);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,W,H);gl.clearColor(...SKY,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.cullFace(gl.FRONT);pass(line,VP,.022);gl.cullFace(gl.BACK);
  gl.useProgram(main);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,shTex);gl.uniform1i(U(main,'shadow'),0);gl.uniform1i(U(main,'tex'),1);gl.uniform3fv(U(main,'eye'),cam);
  pass(main,VP,0);
}
