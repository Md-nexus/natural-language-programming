"""3D shapes on a page: drag or use the arrow keys to spin, assemble while scrolling, or draw as a blueprint."""

import html
import json

from . import runtime as rt
from . import web

FINISHES = ("paint", "glass", "matte", "metal")     # the drawing script counts in this order


def _numbers(what, *values):
    for value in values:
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not -1000 <= value <= 1000:
            raise rt.Failure(f"{what} needs numbers from -1000 to 1000, not {rt.words(value)}.")
    return list(values)


def box_shape(x, y, z, width, height, depth, colour="silver", glows=False):
    return {"kind": "box", "at": _numbers("box_shape", x, y, z), "size": _numbers("box_shape", width, height, depth),
            "colour": rt.words(colour), "glows": rt.truth(glows)}


def curve_shape(slices, colour, finish="paint", arches=None):
    """A smooth body from cross-sections, back to front: [x, bottom, top, half_width, top_half_width].

    The last number is optional. arches cuts round wheel openings: [[x, y, radius], ...]."""
    if not isinstance(slices, list) or not 2 <= len(slices) <= 40 or not all(
            isinstance(s, list) and len(s) in (4, 5) for s in slices):
        raise rt.Failure("curve_shape needs 2 to 40 slices, each [x, bottom, top, half_width]. "
                         "A fifth number sets the half width at the top.")
    for one in slices:
        _numbers("curve_shape", *one)
    if rt.words(finish) not in FINISHES:
        raise rt.Failure(f'There is no finish called "{rt.words(finish)}". Choose from: {", ".join(FINISHES)}.')
    arches = [] if arches is None else arches
    if not isinstance(arches, list) or len(arches) > 8 or not all(isinstance(a, list) and len(a) == 3 for a in arches):
        raise rt.Failure("arches needs a list of [x, y, radius].")
    for one in arches:
        _numbers("curve_shape", *one)
    return {"kind": "curve", "at": [0, 0, 0], "size": [1], "slices": slices, "colour": rt.words(colour),
            "finish": rt.words(finish), "arches": arches}


def wheel_shape(x, y, z, radius, width, colour="silver", spokes=0):
    return {"kind": "wheel", "at": _numbers("wheel_shape", x, y, z), "size": _numbers("wheel_shape", radius, width),
            "colour": rt.words(colour), "spokes": min(20, int(_numbers("wheel_shape", spokes)[0]))}


def show_3d(shapes, description, on_scroll=False, look="solid", behind_page=False):
    current = web._visit("show_3d")
    if not isinstance(shapes, list) or not 0 < len(shapes) <= 200 or not all(
            isinstance(s, dict) and s.get("kind") in ("box", "wheel", "curve") for s in shapes):
        raise rt.Failure("show_3d needs a list of 1 to 200 shapes made by box_shape, curve_shape or wheel_shape.")
    if rt.words(look) not in ("solid", "blueprint"):
        raise rt.Failure('show_3d looks are "solid" and "blueprint".')
    kinds = "hn3d" + (" blueprint" if rt.words(look) == "blueprint" else "") + (" behind" if rt.truth(behind_page) else "")
    current.parts.append(f'<canvas class="{kinds}" tabindex="{-1 if rt.truth(behind_page) else 0}" role="img" '
                         f'aria-label="{html.escape(rt.words(description))}" data-shapes="{html.escape(json.dumps(shapes))}" '
                         f'data-scroll="{int(rt.truth(on_scroll))}"></canvas>')


# Kept outside the page's body, so it carries on (with the same angle) when a click updates the page.
SCRIPT = """<style>body:has(.hn3d){max-width:72rem}.hn3d{width:100%;height:70vh;border-radius:18px;align-self:flex-start;position:sticky;top:0;z-index:1;background:radial-gradient(ellipse at 50% 40%,#3a4252,#090b0f 75%);touch-action:pan-y;cursor:grab}body:has(.top_menu) .hn3d{top:5rem}@media(max-width:40rem){.hn3d{height:45vh}}
.hn3d.blueprint{background-color:#08182e;background-image:linear-gradient(#7fb6ff17 1px,transparent 1px),linear-gradient(90deg,#7fb6ff17 1px,transparent 1px),linear-gradient(#7fb6ff0a 1px,transparent 1px),linear-gradient(90deg,#7fb6ff0a 1px,transparent 1px);background-size:120px 120px,120px 120px,24px 24px,24px 24px}
canvas.hn3d.behind,body:has(.top_menu) canvas.hn3d.behind{position:fixed;inset:0;width:100%;height:100vh;border-radius:0;z-index:-1;pointer-events:none}
body:has(.hn3d.behind) section{max-width:26rem;min-height:85vh;display:flex;flex-direction:column;justify-content:center}
.swatches{display:flex;flex-wrap:wrap;gap:8px;margin:.5rem 0 1rem}.swatch{width:34px;height:34px;padding:0;border-radius:8px;border:2px solid #8886}.swatch:hover{transform:scale(1.15)}.swatch[aria-pressed=true]{border-color:#fff;box-shadow:0 0 0 2px #2f7bff}</style>
<script>(()=>{let yaw=.65,pitch=.3,last=null;const still=matchMedia("(prefers-reduced-motion: reduce)");
const canvas=e=>e.target.classList&&e.target.classList.contains("hn3d");
addEventListener("pointerdown",e=>{if(canvas(e))last=[e.clientX,e.clientY]});addEventListener("pointerup",()=>last=null);addEventListener("pointercancel",()=>last=null);
addEventListener("pointermove",e=>{if(!last)return;yaw+=(e.clientX-last[0])/100;pitch=Math.max(-.1,Math.min(1.3,pitch+(e.clientY-last[1])/150));last=[e.clientX,e.clientY]});
addEventListener("keydown",e=>{if(!canvas(e))return;const k={ArrowLeft:[-.2,0],ArrowRight:[.2,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(k){e.preventDefault();yaw+=k[0];pitch=Math.max(-.1,Math.min(1.3,pitch+k[1]))}});
const TAU=Math.PI*2,made=new Map(),ink=document.createElement("canvas").getContext("2d");
function rgb(c){ink.fillStyle="#888";ink.fillStyle=c;const h=ink.fillStyle;return[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255)}
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],unit=a=>{const l=Math.hypot(...a)||1;return[a[0]/l,a[1]/l,a[2]/l]};
function tri(out,pts,ns,col,m){for(let i=0;i<3;i++)out.push(...pts[i],...col,...ns[i],m)}
function flat(out,f,col,m,inside){let n=unit(cross(sub(f[1],f[0]),sub(f[2],f[0])));if(dot(n,sub(f[0],inside))<0)n=n.map(v=>-v);for(let k=1;k<f.length-1;k++)tri(out,[f[0],f[k],f[k+1]],[n,n,n],col,m)}
// A grid of points (rows of rings) drawn with smooth normals that face away from each row's centre.
function skin(out,rows,centres,col,m){const R=rows.length,N=rows[0].length,ns=rows.map((row,k)=>row.map((p,i)=>{const a=sub(rows[Math.min(R-1,k+1)][i],rows[Math.max(0,k-1)][i]),b=sub(row[(i+1)%N],row[(i+N-1)%N]);let n=unit(cross(a,b));if(dot(n,sub(p,centres[k]))<0)n=n.map(v=>-v);return n}));
for(let k=1;k<R;k++)for(let i=0;i<N;i++){const j=(i+1)%N;tri(out,[rows[k-1][i],rows[k-1][j],rows[k][j]],[ns[k-1][i],ns[k-1][j],ns[k][j]],col,m);tri(out,[rows[k-1][i],rows[k][j],rows[k][i]],[ns[k-1][i],ns[k][j],ns[k][i]],col,m)}}
const spline=(a,b,c,d,t)=>.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t);
function curve(s){const src=s.slices.map(v=>v.length>4?v:[...v,v[3]*.92]),steps=Math.max(3,Math.ceil(84/(src.length-1))),all=[];
for(let k=0;k<src.length-1;k++){const a=src[Math.max(0,k-1)],b=src[k],c=src[k+1],d=src[Math.min(src.length-1,k+2)];for(let j=0;j<steps+(k===src.length-2?1:0);j++)all.push(b.map((v,i)=>i?spline(a[i],v,c[i],d[i],j/steps):v+(c[0]-v)*j/steps))}
const N=56,q=v=>Math.sign(v)*Math.pow(Math.abs(v),.42),rows=[],centres=[];
for(const[X,lo,hi,hw,tw]of all){const mid=(lo+hi)/2,half=Math.max(.01,(hi-lo)/2),row=[];for(let i=0;i<N;i++){const t=i*TAU/N,u=q(Math.sin(t));let y=mid+u*half,z=q(Math.cos(t))*hw*(1-(1-tw/(hw||1))*Math.pow(Math.max(0,u),1.6));
for(const[ax,ay,r]of s.arches)if(Math.abs(z)>hw*.5&&Math.abs(X-ax)<r)y=Math.max(y,ay+Math.sqrt(r*r-(X-ax)*(X-ax)));row.push([X,y,z])}rows.push(row);centres.push([X,mid,0])}
return{rows,centres}}
function lathe(x,y,z,profile,N){const rows=profile.map(([dz,r])=>Array.from({length:N},(_,i)=>[x+r*Math.cos(i*TAU/N),y+r*Math.sin(i*TAU/N),z+dz]));return{rows,centres:profile.map(([dz])=>[x,y,z+dz*.4])}}
function geometry(s){const t=[],l=[],[x,y,z]=s.at,white=[.62,.8,1],faint=[.22,.34,.52],line=(a,b,c)=>{for(const p of[a,b])l.push(...p,...(c||white),0,0,1,6)},loop=(pts,c)=>pts.forEach((p,i)=>line(p,pts[(i+1)%pts.length],c));
if(s.kind==="box"){const[w,h,d]=s.size,p=i=>[x+(i&1?w:-w)/2,y+(i&2?h:-h)/2,z+(i&4?d:-d)/2],col=rgb(s.colour);
for(const f of[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])flat(t,f.map(p),col,s.glows?4:0,s.at);
for(const[a,b]of[[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]])line(p(a),p(b))}
else if(s.kind==="curve"){const{rows,centres}=curve(s),col=rgb(s.colour),m={paint:0,glass:1,matte:2,metal:3}[s.finish];skin(t,rows,centres,col,m);
for(const[k,dir]of[[0,-1],[rows.length-1,1]]){const row=rows[k],c=centres[k],n=[dir,0,0];row.forEach((p,i)=>tri(t,[c,p,row[(i+1)%row.length]],[n,n,n],col,m))}
rows.forEach((row,k)=>{if(k%12===0||k===rows.length-1)loop(row,k&&k<rows.length-1?faint:white)});
for(let i=0;i<56;i+=7)for(let k=1;k<rows.length;k++)line(rows[k-1][i],rows[k][i],i%14?faint:white)}
else{const[r,w]=s.size,o=Math.sign(z)||1,rim=rgb(s.colour),N=44,at=(rad,a,dz)=>[x+rad*Math.cos(a),y+rad*Math.sin(a),z+o*dz],ring=(rad,dz)=>Array.from({length:N},(_,i)=>at(rad,i*TAU/N,dz)),
disc=(rad,dz,col,m)=>{const c=[x,y,z+o*dz],p=ring(rad,dz),n=[0,0,o];p.forEach((v,i)=>tri(t,[c,v,p[(i+1)%N]],[n,n,n],col,m))},turn=(prof,col,m)=>{const g=lathe(x,y,z,prof.map(([dz,rad])=>[o*dz,rad]),N);skin(t,g.rows,g.centres,col,m)};
turn([[-w/2,r*.7],[-w*.52,r*.86],[-w*.42,r*.97],[-w*.25,r],[w*.25,r],[w*.42,r*.97],[w*.52,r*.86],[w/2,r*.7]],[.055,.058,.065],2);
turn([[w*.48,r*.72],[w*.55,r*.69],[w*.5,r*.64],[w*.2,r*.63]],rim,3);disc(r*.63,w*.14,[.03,.03,.035],2);
if(s.spokes){disc(r*.47,w*.2,[.45,.46,.48],3);const cal=[];for(let i=0;i<=8;i++){const a=2.5+i*.14;cal.push([at(r*.34,a,w*.26),at(r*.52,a,w*.26)])}for(let i=0;i<8;i++)flat(t,[cal[i][0],cal[i][1],cal[i+1][1],cal[i+1][0]],[.75,.04,.04],0,[x,y,z]);
for(let k=0;k<s.spokes;k++){const a=k*TAU/s.spokes,n=Math.min(.2,1.1/s.spokes),f=[at(r*.12,a-n*1.6,w*.48),at(r*.65,a-n*.55,w*.44),at(r*.65,a+n*.55,w*.44),at(r*.12,a+n*1.6,w*.48)],b=f.map(p=>[p[0],p[1],p[2]-o*w*.16]),mid=at(r*.4,a,w*.38);
flat(t,f,rim,3,mid);for(let i=0;i<4;i++)flat(t,[f[i],f[(i+1)%4],b[(i+1)%4],b[i]],rim,3,mid);loop(f)}}
disc(r*.15,w*.52,rim,3);turn([[w*.52,r*.15],[w*.4,r*.17]],rim,3);
for(const[rad,dz,c]of[[r,w/2,white],[r,-w/2,faint],[r*.92,w/2,faint],[r*.72,w/2,white],[r*.63,w/2,faint],[r*.15,w/2,white]])loop(ring(rad,dz),c);
for(let i=0;i<8;i++)line(at(r,i*TAU/8,-w/2),at(r,i*TAU/8,w/2),faint);line(at(r*1.3,0,w/2),at(r*1.3,Math.PI,w/2),faint);line(at(r*1.3,TAU/4,w/2),at(r*1.3,-TAU/4,w/2),faint)}
return{t,l}}
const VS="attribute vec3 p,c,n;attribute float m;uniform vec4 turn;uniform vec3 view,shift;uniform vec2 pan;uniform float dot_size;varying vec3 col,nor;varying float mat;vec3 spin(vec3 a){float u=a.x*turn.x+a.z*turn.y,v=a.z*turn.x-a.x*turn.y;return vec3(u,a.y*turn.z-v*turn.w,v*turn.z+a.y*turn.w);}void main(){vec3 q=spin(p+shift);float far=view.z*6.,w=(far-q.z)/far;nor=spin(n);col=c;mat=m;gl_Position=vec4(q.x*view.x*1.0+pan.x*w,q.y*view.y+pan.y*w,-q.z/(view.z*3.)*w,w);gl_PointSize=dot_size;}";
const FS="precision mediump float;uniform float halo,fade;varying vec3 col,nor;varying float mat;vec3 room(vec3 r){vec3 c=r.y<0.?mix(vec3(.11,.11,.13),vec3(.02,.02,.025),min(1.,-r.y*3.)):mix(vec3(.2,.23,.29),vec3(.5,.58,.72),smoothstep(0.,.8,r.y));c+=vec3(.65,.68,.72)*exp(-pow((r.y-.14)*11.,2.));c+=vec3(.9)*smoothstep(.55,.62,r.y)*smoothstep(.86,.78,r.y);c+=vec3(.45)*exp(-pow((r.x+.6)*9.,2.))*step(0.,r.y);return c;}void main(){if(halo>.5){float a=max(0.,1.-2.*length(gl_PointCoord-.5));a*=a*.8;gl_FragColor=vec4(col*a,a);return;}if(mat>5.5){gl_FragColor=vec4(col,max(col.r,max(col.g,col.b)))*fade;return;}if(mat>4.5){float a=.65*smoothstep(1.,.25,length(col.xy))*fade;gl_FragColor=vec4(0.,0.,0.,a);return;}if(mat>3.5){gl_FragColor=vec4(col*1.15,1.);return;}vec3 n=normalize(nor);if(n.z<-.25)n=-n;vec3 L=normalize(vec3(-.35,.75,.55)),r=reflect(vec3(0.,0.,-1.),n),e=room(r);float d=max(dot(n,L),0.),k=.3+.7*d+.12*n.y,f=.04+.96*pow(1.-clamp(n.z,0.,1.),4.),s=pow(max(dot(r,L),0.),48.);vec3 o;if(mat<.5)o=col*k+e*(.08+f*.55)+vec3(s*.7);else if(mat<1.5)o=col*.35+e*(.22+f*.7)+vec3(s);else if(mat<2.5)o=col*(k+.2)+vec3(s*.04);else o=col*(e*.85+.25+.35*d)+vec3(s*.6);gl_FragColor=vec4(o,1.);}";
function setup(c){const gl=c.getContext("webgl",{antialias:true});if(!gl)return null;const pr=gl.createProgram();
for(const[type,src]of[[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,FS]]){const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(sh));gl.attachShader(pr,sh)}
gl.linkProgram(pr);gl.useProgram(pr);gl.depthFunc(gl.LEQUAL);const o={gl,key:null,at:["p","c","n","m"].map(a=>gl.getAttribLocation(pr,a))};for(const k of["turn","view","shift","pan","dot_size","halo","fade"])o[k]=gl.getUniformLocation(pr,k);made.set(c,o);return o}
function upload(o,data){const gl=o.gl,b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);return{b,n:data.length/10}}
function bind(o,part){const gl=o.gl;gl.bindBuffer(gl.ARRAY_BUFFER,part.b);o.at.forEach((a,i)=>{gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,i<3?3:1,gl.FLOAT,false,40,i*12)})}
function build(o,shapes,blue){const geo=shapes.map(geometry),low=[1e9,1e9,1e9],high=[-1e9,-1e9,-1e9];
for(const g of geo)for(let i=0;i<g.t.length;i+=10)for(let a=0;a<3;a++){low[a]=Math.min(low[a],g.t[i+a]);high[a]=Math.max(high[a],g.t[i+a])}
const mid=low.map((v,a)=>(v+high[a])/2),move=d=>{for(let i=0;i<d.length;i+=10)for(let a=0;a<3;a++)d[i+a]-=mid[a];return d};
o.reach=Math.max((high[0]-low[0])/2,(high[1]-low[1])/2,(high[2]-low[2])/2,.1);
o.parts=geo.map((g,n)=>{const s=shapes[n],part={mesh:upload(o,blue?[]:move(g.t)),lines:upload(o,blue?move(g.l):[])};if(s.glows&&!blue)part.halo=upload(o,move([...s.at,...rgb(s.colour),0,0,1,4]));return part});
const floor=[],y=low[1]-.02,X=(high[0]-low[0])*.62,Z=(high[2]-low[2])*.75,cx=mid[0],cz=mid[2];
if(blue){const col=[.3,.46,.7],seg=(a,b)=>{for(const p of[a,b])floor.push(...p,...col,0,0,1,6)},y0=y-.35,z0=high[2]+.7;
for(let x=low[0]-1;x<high[0]+1;x+=.5){seg([x,y,cz],[x+.3,y,cz])}seg([low[0],y0,z0],[high[0],y0,z0]);for(const x of[low[0],high[0]]){seg([x,y0-.25,z0],[x,y0+.25,z0]);seg([x,y,z0],[x,y0,z0])}
for(const z of[low[2],high[2]])seg([low[0]-.6,y,z],[high[0]+.6,y,z]);seg([low[0]-.7,low[1],cz],[low[0]-.7,high[1],cz]);for(const v of[low[1],high[1]])seg([low[0]-.95,v,cz],[low[0]-.45,v,cz])}
else{const c=(u,v)=>[cx+u*X,y,cz+v*Z,u,v,0,0,1,0,5];for(const[u,v]of[[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])floor.push(...c(u,v))}
o.floor=upload(o,move(floor))}
function draw(c){const o=made.get(c)||setup(c);if(!o)return;const gl=o.gl,W=c.clientWidth,H=c.clientHeight,ratio=Math.min(2,devicePixelRatio||1),pw=Math.round(W*ratio),ph=Math.round(H*ratio);
if(c.width!==pw||c.height!==ph){c.width=pw;c.height=ph}
const blue=c.classList.contains("blueprint"),behind=c.classList.contains("behind");
if(o.key!==c.dataset.shapes){build(o,JSON.parse(c.dataset.shapes),blue);o.key=c.dataset.shapes}
const box=c.closest(".columns")||document.body,room=behind?document.documentElement.scrollHeight-innerHeight:box.offsetHeight-H,moved=behind?scrollY:-box.getBoundingClientRect().top;
const p=c.dataset.scroll==="1"&&!still.matches&&room>0?Math.max(0,Math.min(1,moved/(room*.75))):1,done=c.dataset.scroll==="1"?.2+.8*p:1;
const a=behind?.05+p*.65:yaw,b=behind?.12+p*.22:pitch,wide=behind&&W>760,N=o.parts.length,reach=o.reach;
const scale=Math.min(wide?W*.56:W,H*1.5)/(reach*(behind?2.5:2.3)),far=reach;
gl.viewport(0,0,pw,ph);gl.depthMask(true);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
gl.uniform4f(o.turn,Math.cos(a),Math.sin(a),Math.cos(b),Math.sin(b));gl.uniform3f(o.view,scale*2/W,scale*2/H,far);gl.uniform2f(o.pan,wide?.4:0,behind&&!wide?-.35:0);gl.uniform1f(o.halo,0);
const soft=behind&&!wide?.4:1;gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
gl.disable(gl.DEPTH_TEST);gl.uniform3f(o.shift,0,0,0);gl.uniform1f(o.fade,blue?soft*p:done);bind(o,o.floor);gl.drawArrays(blue?gl.LINES:gl.TRIANGLES,0,o.floor.n);
if(!blue){gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.uniform1f(o.fade,1)}
const places=o.parts.map((part,n)=>{const got=Math.max(0,Math.min(1,done*(N+2)/3-n/3)),gone=(1-got)*(1-got)*reach*(blue?.9:.45),way=[[0,1,0],[-1,0,0],[0,0,1],[1,0,0],[0,0,-1]][n%5];return{got,shift:way.map(v=>v*gone)}});
o.parts.forEach((part,n)=>{const{got,shift}=places[n];gl.uniform3f(o.shift,...shift);if(blue){if(got<=0)return;gl.uniform1f(o.fade,soft*(.25+.75*got));bind(o,part.lines);gl.drawArrays(gl.LINES,0,Math.floor(part.lines.n*Math.min(1,got*1.25)/2)*2)}else{bind(o,part.mesh);gl.drawArrays(gl.TRIANGLES,0,part.mesh.n)}});
gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.depthMask(false);gl.uniform1f(o.halo,1);gl.uniform1f(o.dot_size,scale*ratio*1.4);
o.parts.forEach((part,n)=>{if(!part.halo)return;gl.uniform3f(o.shift,...places[n].shift);bind(o,part.halo);gl.drawArrays(gl.POINTS,0,1)})}
(function frame(){for(const[c,o]of made)if(!c.isConnected){const lose=o.gl.getExtension("WEBGL_lose_context");if(lose)lose.loseContext();made.delete(c)}
document.querySelectorAll("canvas.hn3d").forEach(draw);requestAnimationFrame(frame)})()})()</script>"""
