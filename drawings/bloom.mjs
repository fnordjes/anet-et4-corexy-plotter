// "Bloom": cubes in a sunflower spiral, growing and tipping outwards.
import * as THREE from 'three'; import fs from 'fs';
import * as K from './core.mjs';
const V=THREE.Vector3, seed=+(process.argv[2]||7), out=process.argv[3]||'geo.json';
const rnd=K.mulberry32(seed), S=JSON.parse(JSON.stringify(K.DEFAULT_SCENE));
const R=()=>rnd()*2-1;
const N=34, GA=Math.PI*(3-Math.sqrt(5)), pos=[];
for(let i=0;i<N;i++){const a=i*GA+seed*.37,r=Math.pow(i+1.1,.56);pos.push([r*Math.cos(a),r*Math.sin(a)*1.45,a,i/(N-1)])}
pos.forEach(([x,y,a,t],i)=>{
  const near=Math.min(...pos.filter((_,k)=>k!==i).map(q=>Math.hypot(q[0]-x,q[1]-y)));
  const s=near*(.80+.02*t), tilt=.45+.5*t, ax=new V(-Math.sin(a),Math.cos(a),0);   // tip outwards, more at the rim
  const q=new THREE.Quaternion().setFromAxisAngle(ax,tilt).multiply(new THREE.Quaternion().setFromAxisAngle(new V(0,0,1),a+Math.PI/4));
  const e=new THREE.Euler().setFromQuaternion(q);
  S.cubes.push({p:[x,y,-1.5*t],r:[e.x,e.y,e.z],s:[s,s,s]});
});
Object.assign(S.gen,{seed,count:S.cubes.length});
S.style={...S.style,cube:'#f2c500',shadow:'#1f7a3a',background:'#ffffff'};
S.light={azimuth:62,elevation:38}; S.output={width:1800,height:2670};
S.camera={fov:24,position:[0,0,16],target:[0,0,0]};
Object.assign(S.camera,K.fitCamera(THREE,S,1.2));
fs.writeFileSync(out.replace('.json','-scene.json'),JSON.stringify(S,null,1));
const W=1800,H=2670,cam=new THREE.PerspectiveCamera(S.camera.fov,W/H,.05,1e5);
cam.position.fromArray(S.camera.position);cam.lookAt(new V().fromArray(S.camera.target));cam.updateMatrixWorld(true);cam.updateProjectionMatrix();
const P=p=>{const t=p.clone().project(cam);return[(t.x+1)*W/20,(1-t.y)*H/20]}; // mm
const eye=cam.position.clone(),toL=K.lightVector(THREE,S.light),L=toL.clone().negate(),sol=K.cubeSolids(THREE,S.cubes);
const basis=n=>{const a=Math.abs(n.x)<.9?new V(1,0,0):new V(0,1,0);const u=new V().crossVectors(n,a).normalize();return{u,v:new V().crossVectors(n,u)}};
const faces=[];
sol.forEach((so,ci)=>{for(let a=0;a<3;a++)for(let sd=0;sd<2;sd++){const b=(a+1)%3,c=(a+2)%3,base=sd<<a;
  let vs=[base,base|1<<b,base|1<<b|1<<c,base|1<<c].map(i=>so.verts[i].clone());
  const n=new V().subVectors(vs[1],vs[0]).cross(new V().subVectors(vs[2],vs[0])).normalize();
  const fc=vs.reduce((s,v)=>s.add(v),new V()).multiplyScalar(.25);
  if(n.dot(fc.sub(so.center))<0){vs.reverse();n.negate()}
  const w=n.dot(vs[0]); if(n.dot(eye)-w<=1e-7)continue;
  faces.push({id:faces.length,cube:ci,axis:a,verts:vs,n,w,lum:n.dot(toL),shadows:[]});}});
for(const f of faces){ if(f.lum<=1e-6)continue; const{u,v}=basis(f.n),nL=f.n.dot(L),fuv=f.verts.map(p=>[p.dot(u),p.dot(v)]);
  sol.forEach((so,k)=>{if(k===f.cube)return;const pts=K.clipSolid(so,f.n,f.w+2e-3);if(!pts.length)return;
   let h=K.hull(pts.map(p=>{const q=p.clone().addScaledVector(L,-(f.n.dot(p)-f.w)/nL);return[q.dot(u),q.dot(v)]}));if(h.length<3)return;
   h=K.clipConvex(h,fuv);if(h.length<3||Math.abs(K.area(h))<1e-4)return;
   f.shadows.push(h.map(([a,b])=>P(u.clone().multiplyScalar(a).addScaledVector(v,b).addScaledVector(f.n,f.w))))})}
S.ground.shadow=false;const g=K.groundLevel(THREE,S,sol),ground=[];
if(0)for(const so of sol){const pts=K.clipSolid(so,new V(0,1,0),g);const h=K.hull(pts.map(p=>{const q=p.clone().addScaledVector(L,-(p.y-g)/L.y);return[q.x,q.z]}));if(h.length>2)ground.push(h.map(([x,z])=>P(new V(x,g,z))))}
const ord=[];K.backToFront(K.buildBSP(faces.map(f=>({verts:f.verts,face:f}))),eye,ord);
fs.writeFileSync(out,JSON.stringify({ground,faces:faces.map(f=>({lum:f.lum,ny:f.n.y,q:f.verts.map(P),v:f.verts.map(v=>v.toArray()),shadows:f.shadows})),order:ord.map(o=>({f:o.face.id,p:o.verts.map(P)}))}));
console.log('seed',seed,'cubes',S.cubes.length,'faces',faces.length,'frags',ord.length);
