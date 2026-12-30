import * as THREE from 'three';
import {OrbitControls} from './vendor/OrbitControls.js';
import {STLLoader} from './vendor/STLLoader.js';
import {RoomEnvironment} from './vendor/RoomEnvironment.js';
import {loadManifests, decodeHash, encodeHash, PRESETS, makePreset, normalizeCompare, frontLegend, selectModel, selectLegend, keySceneRotation, boardOutline} from './state.js';

const $ = selector => document.querySelector(selector);
const MODEL_ROOT = '../models/';
const pitch = 19.05;
const palette = ['#04161b','#0b1f26','#00e5ff','#e8edf2','#2a2f36','#ffffff','#000000'];
const finishNames = {matte:'PLA mate',silk:'PLA seda',petg:'PETG translúcido',gloss:'PLA brillante con barniz',marble:'Mármol de restos de filamento'};
const legendNames = {none:'Ninguna',orb:'Orbe',v:'V',letter:'Letras'};
const zoneNames = {alpha:'Alfas',edge:'Bordes',thumb:'Pulgares'};
const presetNames = Object.fromEntries([...PRESETS.map(p=>[p.id,p.name]),['custom','Personalizado']]);
const validColor = (v, fallback='#00e5ff') => /^#[0-9a-f]{6}$/i.test(v || '') ? v.toLowerCase() : fallback;
function preset(id) { return makePreset(id,manifest); }
function safeState(value) {
  const id = Object.hasOwn(presetNames,value.preset) ? value.preset : 'velion';
  const state = preset(id);
  if (value.zones && typeof value.zones === 'object') for (const zone of Object.keys(state.zones)) {
    const src = value.zones[zone]; if (!src || typeof src !== 'object') continue;
    const z = state.zones[zone];
    if (manifest.profiles.some(p=>p.id===src.profile&&!p.unavailable)) z.profile=src.profile;
    if (Object.hasOwn(finishNames,src.finish)) z.finish=src.finish;
    if (Object.hasOwn(legendNames,src.legend)) z.legend=src.legend;
    z.color=validColor(src.color,z.color); z.legendColor=validColor(src.legendColor,z.legendColor);
    if (typeof src.lit === 'boolean') z.lit=src.lit;
    if (['normal','saddle','saddle-tilted'].includes(src.thumbVariant)) z.thumbVariant=src.thumbVariant;
  }
  if (['scaled','original'].includes(value.size)) state.size=value.size;
  if (['iso','front','top','side'].includes(value.camera)) state.camera=value.camera;
  if (typeof value.lights==='boolean') state.lights=value.lights;
  state.lightColor=validColor(value.lightColor,state.lightColor);
  if (Number.isFinite(Number(value.intensity))) state.intensity=Math.max(0,Math.min(2,Number(value.intensity)));
  if (typeof value.frontLegends==='boolean') state.frontLegends=value.frontLegends;
  if (['editor','catalog','compare','kit'].includes(value.view)) state.view=value.view;
  state.compare=normalizeCompare(value.compare||['velion','orbita','artesanal','gradiente']);
  return state;
}
let manifest, state, zone='alpha', revision=0, disposed=false;
const loader = new STLLoader(), geometries = new Map(), fallbackGeometries = new Map(), primitiveGeometries = new Map();
const canvas = $('#canvas');
const renderer = new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.outputColorSpace=THREE.SRGBColorSpace; renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.toneMappingExposure=1.35;
const environmentGenerator = new THREE.PMREMGenerator(renderer);
const room = new RoomEnvironment();
const environment = environmentGenerator.fromScene(room,0.04).texture;
room.dispose(); environmentGenerator.dispose();
const camera = new THREE.PerspectiveCamera(34,1,1,1800);
const controls = new OrbitControls(camera,canvas);
controls.enableDamping=true; controls.dampingFactor=.12; controls.minDistance=150; controls.maxDistance=900; controls.maxPolarAngle=Math.PI*.49; controls.target.set(0,0,0);
let viewScenes=[], sceneRevision=0, cameraName='iso', missing=false, raf=0;
function cameraPreset(name) {
  cameraName=name;
  const targets={iso:[190,205,275],front:[0,95,340],top:[0,380,.1],side:[350,75,0]};
  camera.position.set(...(targets[name]||targets.iso)); controls.target.set(0,0,0); controls.update();
  document.querySelectorAll('[data-camera]').forEach(b=>b.classList.toggle('active',b.dataset.camera===name)); invalidate();
}
function invalidate(){ if (!raf && !disposed) raf=requestAnimationFrame(draw); }
function markReady(current){requestAnimationFrame(()=>requestAnimationFrame(()=>{if(current===revision&&!disposed)window.__shotReady=true;}));}
function draw(){
  raf=0; const w=canvas.clientWidth,h=canvas.clientHeight; if(!w||!h)return;
  renderer.setSize(w,h,false); const compare=state?.view==='compare';
  renderer.setScissorTest(compare);
  if(compare){ const rows=viewScenes.length>2?2:1; for(let i=0;i<viewScenes.length;i++) { const x=(i%2)*w/2,y=(rows-1-Math.floor(i/2))*h/rows; renderer.setViewport(x,y,w/2,h/rows); renderer.setScissor(x,y,w/2,h/rows); const c=camera.clone(); c.aspect=(w/2)/(h/rows); c.position.set(190,205,275); c.lookAt(0,0,0); c.updateProjectionMatrix(); renderer.render(viewScenes[i],c); } }
  else if(viewScenes[0]){ renderer.setViewport(0,0,w,h); camera.aspect=w/h; camera.updateProjectionMatrix(); renderer.render(viewScenes[0],camera); }
  renderer.setScissorTest(false);
  if(viewScenes.length && sceneRevision===revision && state.view!=='catalog') markReady(revision);
  if(controls.update()) invalidate();
}
controls.addEventListener('change',invalidate);
window.addEventListener('resize',invalidate);
function roundShape(width,height,radius){const x=-width/2,y=-height/2,s=new THREE.Shape();s.moveTo(x+radius,y);s.lineTo(x+width-radius,y);s.quadraticCurveTo(x+width,y,x+width,y+radius);s.lineTo(x+width,y+height-radius);s.quadraticCurveTo(x+width,y+height,x+width-radius,y+height);s.lineTo(x+radius,y+height);s.quadraticCurveTo(x,y+height,x,y+height-radius);s.lineTo(x,y+radius);s.quadraticCurveTo(x,y,x+radius,y);return s;}
function capGeometry(profile,size,row){
  const key=[profile,size,row].join(':'); if(fallbackGeometries.has(key))return fallbackGeometries.get(key);
  const height=profile==='sa'?12:profile==='low'?5.2:profile==='flat'?6:7.5, depth=size==='1.5u'?27:18;
  const geo=new THREE.BoxGeometry(17.3,depth-.7,height,16,20,4); geo.translate(0,0,height/2);
  const pos=geo.attributes.position;
  for(let i=0;i<pos.count;i++){let x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i);const t=Math.max(0,z/height); const scale=1-.12*t;x*=scale;y*=scale;if(profile!=='flat'&&z>height-.01){const dish=Math.max(0,1-(x*x/45+y*y/(depth*depth*.16))); z-=dish*(profile==='low'?1:1.7);} if((profile==='sa'||profile==='low')&&z>height*.6)z+=y*(row==='r1'?.08:row==='r3'?-.08:0);pos.setXYZ(i,x,y,z);}
  geo.computeVertexNormals();fallbackGeometries.set(key,geo);return geo;
}
async function geometry(file){
  if(!file)return null;
  if(!geometries.has(file)) geometries.set(file,new Promise(resolve=>loader.load(MODEL_ROOT+file,g=>resolve(g),undefined,()=>resolve(null))));
  return geometries.get(file);
}
function ensureUV(g){if(g.getAttribute('uv'))return;g.computeBoundingBox();const p=g.getAttribute('position'),b=g.boundingBox,uv=new Float32Array(p.count*2),w=b.max.x-b.min.x||1,h=b.max.y-b.min.y||1;for(let i=0;i<p.count;i++){uv[i*2]=(p.getX(i)-b.min.x)/w;uv[i*2+1]=(p.getY(i)-b.min.y)/h;}g.setAttribute('uv',new THREE.BufferAttribute(uv,2));}
function findModel(p,z,config){return selectModel(manifest,p,z.profile,z.thumbVariant,config.size);}
function findLegend(p,z,model){return selectLegend(manifest,p,z.profile,z.legend,model);}
function available(legend,profile,z){return manifest.legends.some(l=>l.legend===legend&&l.profile===profile&&manifest.positions.some(p=>p.zone===z&&p.size===l.size&&(l.row==='any'||l.row===p.row)&&(!l.key||l.key===p.key)));}
function marbleTexture(seed){
  const c=document.createElement('canvas');c.width=128;c.height=128;const ctx=c.getContext('2d');
  let n=seed+1;function rnd(){n=(n*1664525+1013904223)>>>0;return n/4294967296;}
  const colors=['#334a4c','#83acaa','#f1c895','#447282','#c6c9bf','#163638'];ctx.fillStyle=colors[Math.floor(rnd()*colors.length)];ctx.fillRect(0,0,128,128);
  for(let i=0;i<28;i++){ctx.strokeStyle=colors[Math.floor(rnd()*colors.length)];ctx.lineWidth=2+rnd()*15;ctx.globalAlpha=.35+rnd()*.5;ctx.beginPath();const y=rnd()*160-16;ctx.moveTo(-10,y);ctx.bezierCurveTo(35,y-60+rnd()*120,90,y-60+rnd()*120,140,y-30+rnd()*60);ctx.stroke();}ctx.globalAlpha=1;
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;return tex;
}
function capMaterial(z,index,gradient){
  let color=z.color;if(gradient!==null)color=new THREE.Color('#080d11').lerp(new THREE.Color('#00e5ff'),gradient);
  const props={color,roughness:.83,metalness:0};
  if(z.finish==='silk') Object.assign(props,{roughness:.28,metalness:.15,sheen:1,sheenRoughness:.3,sheenColor:new THREE.Color('#ae8cf7'),iridescence:.8,iridescenceIOR:1.4});
  if(z.finish==='petg') Object.assign(props,{roughness:.18,transmission:.78,thickness:3,transparent:true,opacity:1,ior:1.46});
  if(z.finish==='gloss') Object.assign(props,{roughness:.18,clearcoat:1,clearcoatRoughness:.1});
  if(z.finish==='marble') Object.assign(props,{color:'#ffffff',map:marbleTexture(index),roughness:.42});
  return new THREE.MeshPhysicalMaterial(props);
}
function primitiveBox(width,depth,height,color,round=3){const key=[width,depth,height,round].join(':');let g=primitiveGeometries.get(key);if(!g){g=new THREE.ExtrudeGeometry(roundShape(width,depth,round),{depth:height,bevelEnabled:true,bevelSize:1,bevelThickness:1,bevelSegments:2,curveSegments:4});primitiveGeometries.set(key,g);}const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,roughness:.65,metalness:.2}));m.rotation.x=-Math.PI/2;m.receiveShadow=true;m.castShadow=true;return m;}
function newScene(){
  const s=new THREE.Scene();s.environment=environment;
  s.add(new THREE.HemisphereLight('#d9ffff','#183038',2));
  const sun=new THREE.DirectionalLight('#efffff',3);sun.position.set(-180,300,220);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.camera.left=-260;sun.shadow.camera.right=260;sun.shadow.camera.top=200;sun.shadow.camera.bottom=-200;sun.shadow.bias=-.0003;s.add(sun);
  const fill=new THREE.DirectionalLight('#00c4e7',1.2);fill.position.set(180,120,-180);s.add(fill);
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(1500,1500),new THREE.ShadowMaterial({opacity:.23}));floor.rotation.x=-Math.PI/2;floor.position.y=-10;floor.receiveShadow=true;s.add(floor);return s;
}
function positionOf(p){return [(p.x-7.5)*pitch,(p.y-1.8)*pitch];}
function addCase(s){
  const board=manifest.board, stack=board?.stackup_mm || {pcb:1.6,switch_plate:1.5,plate_top_above_pcb_top:3.5};
  function layer(points, depth, y, color){
    const shape=new THREE.Shape();
    points.forEach(([x,z],i)=>{const px=(x-7.5)*pitch, py=-(z-1.8)*pitch; if(i===0)shape.moveTo(px,py);else shape.lineTo(px,py);});
    shape.closePath();
    const mesh=new THREE.Mesh(new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:true,bevelSize:.12,bevelThickness:.12,bevelSegments:2}),new THREE.MeshStandardMaterial({color,roughness:.65,metalness:.2}));
    mesh.rotation.x=-Math.PI/2;mesh.position.y=y;mesh.receiveShadow=true;mesh.castShadow=true;s.add(mesh);
  }
  for(const side of ['L','R']){
    const outline=boardOutline(manifest,side);
    if(outline){
      layer(outline,stack.pcb,-stack.plate_top_above_pcb_top-stack.pcb,'#163630');
      layer(outline,stack.switch_plate,-stack.switch_plate,'#0b1418');
      layer(outline,1.5,-8.5,'#071216');
    } else {
      const xy=manifest.positions.filter(p=>p.side===side).map(positionOf), xs=xy.map(p=>p[0]),zs=xy.map(p=>p[1]);
      const min=Math.min(...xs)-12,max=Math.max(...xs)+12,minZ=Math.min(...zs)-12,maxZ=Math.max(...zs)+20;
      const plate=primitiveBox(max-min,maxZ-minZ,4,'#0b1418',8);plate.position.set((min+max)/2,-6,(minZ+maxZ)/2);s.add(plate);
    }
  }
  for(const c of board?.components||[]){
    const [x,z]=positionOf(c);
    if(c.kind==='pro_micro'){
      const part=primitiveBox(18,33,1.2,'#17352b',1);part.position.set(x,-1,z);s.add(part);
    } else if(c.kind==='oled'){
      // Footprint origin is pin 1; display extends towards the controller.
      const oled=primitiveBox(13,30,1,'#020809',1);oled.position.set(x+3.81,4,z-15);s.add(oled);
      const screen=primitiveBox(10,22,.4,'#07545a',.5);screen.position.set(x+3.81,5.2,z-15);s.add(screen);
    } else if(c.kind==='trrs'){
      const jack=primitiveBox(7,12,5,'#161b1d',1);jack.position.set(x,0,z);s.add(jack);
    } else if(c.kind==='standoff'){
      const standoff=new THREE.Mesh(new THREE.CylinderGeometry(2,2,4,12),new THREE.MeshStandardMaterial({color:'#7f8d8c',metalness:.7,roughness:.35}));standoff.position.set(x,-4,z);s.add(standoff);
    }
  }
}
function fallbackLegend(p,z,height){
  if(z.legend==='none')return null;
  const c=document.createElement('canvas');c.width=128;c.height=128;const x=c.getContext('2d');x.strokeStyle=z.legendColor;x.fillStyle=z.legendColor;x.lineWidth=5;x.textAlign='center';x.textBaseline='middle';
  if(z.legend==='letter'){x.font='bold 47px sans-serif';x.fillText((p.label||'').toUpperCase().slice(0,5),64,64,100);}
  else if(z.legend==='v'){x.font='bold 75px sans-serif';x.fillText('V',64,67);}
  else {x.translate(64,64);x.rotate(-.25);x.beginPath();x.ellipse(0,0,45,23,0,0,Math.PI*2);x.stroke();x.rotate(1.5);x.beginPath();x.ellipse(0,0,45,23,0,0,Math.PI*2);x.stroke();}
  const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(14,p.size==='1.5u'?21:14),new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false,opacity:z.lit?.95:.85}));mesh.rotation.x=-Math.PI/2;mesh.position.y=height+.15;return mesh;
}
function addFrontLegend(group,p,z,height){
  const label=frontLegend(window.CORNE_LAYOUT,p); if(!label)return;
  const c=document.createElement('canvas');c.width=256;c.height=96;const ctx=c.getContext('2d');ctx.fillStyle=z.legendColor;ctx.font='bold 58px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(label,128,48,230);
  const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;
  const mark=new THREE.Mesh(new THREE.PlaneGeometry(11,3.8),new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false,side:THREE.DoubleSide}));mark.position.set(0,2+height*.42,(p.size==='1.5u'?27:18)*.5+.08);group.add(mark);
}
async function addKey(s,p,index,config){
  const z=config.zones[p.zone]||config.zones.alpha, model=findModel(p,z,config), legend=z.legend==='none'?null:findLegend(p,z,model);
  const bodyFile=legend?.body||model?.body, body=await geometry(bodyFile), inlay=legend?await geometry(legend.file):null;
  if(!body || (z.legend!=='none'&&!inlay))missing=true;
  const pos=positionOf(p), group=new THREE.Group();group.position.set(pos[0],0,pos[1]);group.rotation.y=keySceneRotation(p);s.add(group);
  const housing=primitiveBox(14,14,2,'#101d20',1);housing.position.y=-.1;group.add(housing);
  if(config.lights){const glow=new THREE.Mesh(new THREE.PlaneGeometry(18,p.size==='1.5u'?27:18),new THREE.MeshBasicMaterial({color:config.lightColor,transparent:true,opacity:Math.min(.7,.18+.23*config.intensity),side:THREE.DoubleSide,depthWrite:false}));glow.rotation.x=-Math.PI/2;glow.position.y=1.5;group.add(glow);}
  let gradient=null;if(config.preset==='gradiente')gradient=Math.min(1,Math.abs(p.x-7.5)/7.5);
  const material=capMaterial(z,index,gradient);if(z.finish==='petg'&&config.lights){material.emissive=new THREE.Color(config.lightColor);material.emissiveIntensity=.12*config.intensity;}
  const cap=body||capGeometry(z.profile,p.size,p.row);if(z.finish==='marble')ensureUV(cap);
  const mesh=new THREE.Mesh(cap,material);mesh.rotation.x=-Math.PI/2;mesh.position.y=2;mesh.castShadow=true;mesh.receiveShadow=true;group.add(mesh);
  if(inlay){const mat=new THREE.MeshPhysicalMaterial({color:z.legendColor,roughness:.35,emissive:z.lit&&config.lights?z.legendColor:'#000000',emissiveIntensity:z.lit&&config.lights?config.intensity:0,transmission:z.lit?.55:0,thickness:1});const mark=new THREE.Mesh(inlay,mat);mark.rotation.x=-Math.PI/2;mark.position.y=2.03;group.add(mark);}
  else if(z.legend!=='none'){const mark=fallbackLegend(p,z,(model?.height_mm||({flat:6,dsa:7.5,sa:12,low:5.2}[z.profile]||7.5))+2);if(mark)group.add(mark);}
  if(config.frontLegends)addFrontLegend(group,p,z,model?.height_mm||7.5);
}
async function boardScene(config){const s=newScene();addCase(s);await Promise.all(manifest.positions.map((p,i)=>addKey(s,p,i,config)));return s;}
async function kitScene(){
  const s=newScene(), kit=manifest.kit;
  const bed=primitiveBox(165,110,3,'#152b30',5);bed.position.y=-5;s.add(bed);
  for(let i=0;i<kit.length;i++){
    const entry=kit[i],x=(i%4-1.5)*34,z=(Math.floor(i/4)-.5)*42;
    for(const part of entry.parts||[]){const g=await geometry(part.file);if(!g){missing=true;continue;}const m=new THREE.Mesh(g,new THREE.MeshPhysicalMaterial({color:validColor(part.suggested_color,'#b0c5c5'),roughness:.5}));m.rotation.x=-Math.PI/2;m.position.set(x,0,z);m.castShadow=true;s.add(m);}
  }
  if(!kit.length)missing=true;return s;
}
function disposeScene(scene){scene.traverse(o=>{if(o.geometry&&!Array.from(fallbackGeometries.values()).includes(o.geometry)&&!Array.from(primitiveGeometries.values()).includes(o.geometry)){/* loaded geometries are shared */ if(o.geometry.type!=='BufferGeometry')o.geometry.dispose();}if(o.material){for(const m of (Array.isArray(o.material)?o.material:[o.material])){if(m.map)m.map.dispose();m.dispose();}}});}
const thumbnails=new Map();
async function catalogThumbnails(current){
  const pixelRatio=renderer.getPixelRatio(), shadows=renderer.shadowMap.enabled;
  renderer.setPixelRatio(1);renderer.shadowMap.enabled=false;
  try {
    for(const item of PRESETS){
      if(current!==revision)return;
      if(!thumbnails.has(item.id)){
        const scene=await boardScene(preset(item.id));if(current!==revision){disposeScene(scene);return;}
        renderer.setSize(320,180,false);renderer.setViewport(0,0,320,180);renderer.setScissorTest(false);
        const c=camera.clone();c.aspect=320/180;c.position.set(190,205,275);c.lookAt(0,0,0);c.updateProjectionMatrix();renderer.render(scene,c);
        thumbnails.set(item.id,canvas.toDataURL('image/png'));disposeScene(scene);
      }
      const img=document.querySelector(`[data-thumb="${item.id}"]`);if(img)img.src=thumbnails.get(item.id);
    }
    if(current===revision)markReady(current);
  } finally {renderer.setPixelRatio(pixelRatio);renderer.shadowMap.enabled=shadows;}
}
async function rebuild(){
  const current=++revision;window.__shotReady=false;missing=false;
  if(state.view==='catalog'){await catalogThumbnails(current);return;}
  const scenes=state.view==='kit'?[await kitScene()]:state.view==='compare'?await Promise.all(state.compare.map(id=>boardScene(preset(id)))):[await boardScene(state)];
  if(current!==revision){scenes.forEach(disposeScene);return;}
  viewScenes.forEach(disposeScene);viewScenes=scenes;sceneRevision=current;$('#notice').hidden=!missing;invalidate();
}
function updateHash(){history.replaceState(null,'',encodeHash(state));}
function renderUI(){
  $('#preset').value=state.preset;$('#preset-description').textContent=PRESETS.find(p=>p.id===state.preset)?.description||'Tu combinación personalizada.';$('#lights').checked=state.lights;$('#light-color').value=state.lightColor;$('#intensity').value=state.intensity;
  document.querySelectorAll('[data-zone]').forEach(b=>b.classList.toggle('active',b.dataset.zone===zone));
  document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('active',b.dataset.view===state.view));
  $('#compare-labels').hidden=state.view!=='compare';$('#kit-labels').hidden=state.view!=='kit';$('#kit-info').hidden=state.view!=='kit';$('#catalog').hidden=state.view!=='catalog';$('#compare-options').hidden=state.view!=='compare';canvas.style.visibility=state.view==='catalog'?'hidden':'visible';
  $('#compare-labels').style.gridTemplateRows=state.compare.length>2?'1fr 1fr':'1fr';$('#compare-labels').innerHTML=state.compare.map(id=>`<span>${escapeHtml(presetNames[id])}</span>`).join('');
  $('#compare-options').innerHTML=PRESETS.map(p=>`<label><input type="checkbox" value="${p.id}" ${state.compare.includes(p.id)?'checked':''}>${escapeHtml(p.name)}</label>`).join('');
  $('#compare-options').querySelectorAll('input').forEach(input=>input.onchange=()=>{const selected=[...$('#compare-options').querySelectorAll('input:checked')].map(el=>el.value);if(selected.length<2||selected.length>4){input.checked=!input.checked;return;}state.compare=selected;updateHash();renderUI();rebuild();});
  controls.enabled=state.view!=='compare'&&state.view!=='catalog';
  const z=state.zones[zone];
  const profileOptions=manifest.profiles.map(p=>`<option value="${escapeHtml(p.id)}" ${p.unavailable?'disabled':''}>${escapeHtml(p.name)}${p.source?' · '+escapeHtml(p.source.author||'')+' / '+escapeHtml(p.source.license||''):''}${p.unavailable?' · solo local':''}</option>`).join('');
  const profile=manifest.profiles.find(p=>p.id===z.profile), source=profile?.source;
  const profileNote=(source?`${escapeHtml(source.model||'')} · ${escapeHtml(source.author||'')} · ${escapeHtml(source.license||'')}`:'')+(manifest.profiles.some(p=>p.unavailable)?'<br>Solo disponible en tu copia local (licencia del autor)':'');
  const legendOptions=Object.entries(legendNames).filter(([id])=>id==='none'||!manifest.legends.length||available(id,z.profile,zone)).map(([id,name])=>`<option value="${id}">${name}</option>`).join('');
  const swatches=palette.map(c=>`<button class="swatch ${c===z.color?'active':''}" data-color="${c}" style="background:${c}" aria-label="Color ${c}" title="${c}"></button>`).join('');
  const thumbOptions=[['normal','Normal'],['saddle','Saddle'],['saddle-tilted','Saddle inclinada']];
  const hasThumbVariants=zone==='thumb'&&manifest.models.some(m=>m.profile===z.profile&&m.row==='thumb'&&['saddle','saddle-tilted'].includes(m.variant_role));
  const hasSizes=manifest.models.some(m=>m.footprint==='original'&&Object.values(state.zones).some(item=>item.profile===m.profile));
  const sizeField=hasSizes?`<label class="field">Tamaño<select id="footprint"><option value="scaled">Escalado 18×18</option><option value="original">Original, más espacio entre teclas</option></select></label>`:'';
  const thumbField=hasThumbVariants?`<label class="field">Variante de pulgar<select id="thumb-variant">${thumbOptions.map(([id,name])=>`<option value="${id}" ${id!=='normal'&&!manifest.models.some(m=>m.profile===z.profile&&m.row==='thumb'&&m.variant_role===id)?'disabled':''}>${name}</option>`).join('')}</select></label>`:'';
  $('#zone-fields').innerHTML=`<label class="field">Perfil<select id="profile">${profileOptions}</select></label><p class="profile-note">${profileNote}</p>${sizeField}${thumbField}<label class="field">Color del cuerpo</label><div class="swatches">${swatches}<input class="color-input" id="body-color" type="color" value="${z.color}" aria-label="Elegir color del cuerpo"></div><label class="field">Acabado<select id="finish">${Object.entries(finishNames).map(([id,n])=>`<option value="${id}">${n}</option>`).join('')}</select></label><label class="field">Leyenda<select id="legend">${legendOptions}</select></label><label class="field">Color de la leyenda <input id="legend-color" type="color" value="${z.legendColor}" aria-label="Color de la leyenda"></label><label class="field"><input id="legend-lit" type="checkbox" ${z.lit?'checked':''}> Translúcida iluminada</label>`;
  $('#profile').value=z.profile;$('#finish').value=z.finish;$('#legend').value=z.legend;
  if(hasSizes){$('#footprint').value=state.size;$('#footprint').onchange=e=>{state.size=e.target.value;customize();};}
  if(hasThumbVariants){$('#thumb-variant').value=z.thumbVariant;$('#thumb-variant').onchange=e=>{z.thumbVariant=e.target.value;customize();};}
  $('#profile').onchange=e=>{z.profile=e.target.value;if(manifest.legends.length&&z.legend!=='none'&&!available(z.legend,z.profile,zone))z.legend='none';customize();};
  $('#finish').onchange=e=>{z.finish=e.target.value;customize();};$('#legend').onchange=e=>{z.legend=e.target.value;customize();};
  $('#legend-color').oninput=e=>{z.legendColor=e.target.value;customize();};$('#legend-lit').onchange=e=>{z.lit=e.target.checked;customize();};
  $('#body-color').oninput=e=>{z.color=e.target.value;customize();};document.querySelectorAll('[data-color]').forEach(b=>b.onclick=()=>{z.color=b.dataset.color;customize();});
  renderPrint();renderKit();
}
function escapeHtml(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fileLink(file){if(!file||file.includes('..')||file.startsWith('/')||!/^[a-z0-9_./-]+\.(stl|3mf)$/i.test(file))return escapeHtml(file||'No disponible');return `<a href="${MODEL_ROOT}${escapeHtml(file)}" download>${escapeHtml(file)}</a>`;}
function renderPrint(){
  const counts=new Map(), missingItems=[];
  function add(file,color,key,part,local){const id=JSON.stringify([file,color,part,!!local]);if(!counts.has(id))counts.set(id,[]);counts.get(id).push(key);}
  for(const p of manifest.positions){const z=state.zones[p.zone]||state.zones.alpha, model=findModel(p,z,state),legend=z.legend==='none'?null:findLegend(p,z,model);let color=z.color;
    if(state.preset==='gradiente'){const c=new THREE.Color('#080d11').lerp(new THREE.Color('#00e5ff'),Math.min(1,Math.abs(p.x-7.5)/7.5));color='#'+c.getHexString();}
    if(legend?.body||model?.body)add(legend?.body||model.body,color,p.key,'Cuerpo',legend?.local_only||model?.local_only);else missingItems.push(p.key);
    if(legend?.file)add(legend.file,z.legendColor,p.key,'Leyenda',legend.local_only);else if(z.legend!=='none')missingItems.push(p.key+' (leyenda)');
  }
  $('#print-list').innerHTML=[...counts.entries()].map(([key,keys])=>{const [file,color,part,local]=JSON.parse(key);return `<div class="print-row"><span><span class="dot-color" style="background:${color}"></span>${escapeHtml(part)}: ${fileLink(file)}${local?' · solo local':''}<br><small>${keys.map(escapeHtml).join(', ')}</small></span><span>${keys.length} × ${color}</span></div>`;}).join('')+(missingItems.length?`<div class="empty">${missingItems.length} piezas aún no disponibles en el manifiesto; la vista aproximada no es imprimible.</div>`:'')+(state.frontLegends?'<div class="empty">Las leyendas frontales son una vista previa y aún no están generadas para impresión.</div>':'');
}
function renderKit(){
  $('#kit-list').innerHTML=manifest.kit.length?manifest.kit.map(entry=>`<div class="kit-row"><strong>${escapeHtml(entry.name)}</strong><p>${escapeHtml(entry.purpose)}</p>${(entry.parts||[]).map(p=>`${fileLink(p.file)} · ${escapeHtml(p.role)} · ${escapeHtml(p.suggested_color||'sin color sugerido')}`).join('<br>')}</div>`).join(''):'<div class="empty">El kit aún no está disponible. Aparecerá aquí cuando termine la generación.</div>';
  $('#kit-labels').textContent=manifest.kit.length?`${manifest.kit.length} PIEZAS · CAMA DE IMPRESIÓN`:'ESPERANDO EL KIT';
}
function customize(){state.preset='custom';updateHash();renderUI();rebuild();}
function switchView(view){state.view=view;updateHash();renderUI();rebuild();}
function setup(){
  $('#preset').innerHTML=PRESETS.map(p=>`<option value="${p.id}">${escapeHtml(p.name)}</option>`).join('')+'<option value="custom">Personalizado</option>';
  $('#catalog').innerHTML=PRESETS.map(p=>`<article class="catalog-card"><img data-thumb="${p.id}" alt="Vista de ${escapeHtml(p.name)}"><div class="catalog-content"><strong>${escapeHtml(p.name)}</strong><p>${escapeHtml(p.description)}</p><button data-open="${p.id}">Abrir</button></div></article>`).join('');
  $('#catalog').querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{const compare=state.compare;state=preset(b.dataset.open);state.compare=compare;updateHash();renderUI();rebuild();});
  $('#preset').onchange=e=>{const view=state.view,compare=state.compare;state=e.target.value==='custom'?{...state,preset:'custom'}:preset(e.target.value);state.view=view;state.compare=compare;updateHash();renderUI();rebuild();};
  document.querySelectorAll('[data-zone]').forEach(b=>b.onclick=()=>{zone=b.dataset.zone;renderUI();});
  document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>switchView(b.dataset.view));
  document.querySelectorAll('[data-camera]').forEach(b=>b.onclick=()=>cameraPreset(b.dataset.camera));
  $('#lights').onchange=e=>{state.lights=e.target.checked;customize();};$('#light-color').oninput=e=>{state.lightColor=e.target.value;customize();};$('#intensity').oninput=e=>{state.intensity=Number(e.target.value);customize();};
  const layers=window.CORNE_LAYOUT?.layers||[];$('#light-layer').insertAdjacentHTML('beforeend',layers.map(l=>`<option value="${validColor(l.color)}">${escapeHtml(l.name)}</option>`).join(''));
  $('#light-layer').onchange=e=>{if(e.target.value!=='custom'){state.lightColor=e.target.value;customize();}};
  $('#save').onclick=()=>{invalidate();requestAnimationFrame(()=>{const a=document.createElement('a');a.download='corne-keycaps.png';a.href=canvas.toDataURL('image/png');a.click();});};
  window.addEventListener('hashchange',()=>{state=safeState(decodeHash(location.hash));renderUI();rebuild();});
  window.addEventListener('pagehide',()=>{disposed=true;cancelAnimationFrame(raf);controls.dispose();viewScenes.forEach(disposeScene);fallbackGeometries.forEach(g=>g.dispose());primitiveGeometries.forEach(g=>g.dispose());geometries.forEach(p=>p.then(g=>g?.dispose()));environment.dispose();renderer.dispose();});
  cameraPreset(state.camera||'iso');renderUI();rebuild();
}
// Public preview is useful for verifying the site without exposing local-only shapes.
const publicPreview=new URLSearchParams(location.search).get('public')==='1';
manifest=await loadManifests(publicPreview?url=>url.endsWith('/manifest.local.json')?Promise.resolve({ok:false,status:404}):fetch(url):fetch);
await Promise.all(manifest.profiles.filter(p=>p.local_only&&!p.unavailable).map(async p=>{const models=manifest.models.filter(m=>m.profile===p.id);if(!models.length){p.unavailable=true;return;}const checks=await Promise.all(models.map(async m=>{try{return (await fetch(MODEL_ROOT+m.body,{method:'HEAD'})).ok;}catch{return false;}}));if(checks.some(ok=>!ok))p.unavailable=true;}));
state=safeState(decodeHash(location.hash));setup();
