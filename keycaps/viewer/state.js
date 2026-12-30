const profiles = [
  {id:'flat', name:'Plana', dished:false, sculpted:false},
  {id:'dsa', name:'DSA', dished:true, sculpted:false},
  {id:'sa', name:'SA esculpida', dished:true, sculpted:true},
  {id:'low', name:'Baja esculpida', dished:true, sculpted:true}
];
export const PRESETS = [
  {id:'velion',name:'Velion núcleo',description:'Alfas oscuras y acentos luminosos con el orbe y la V.'},
  {id:'orbita',name:'Orbes luminosos',description:'Orbes iluminados en las teclas de acento.'},
  {id:'ergonomica',name:'Ergonómica Velion',description:'Superficies esculpidas con acentos planos y V.'},
  {id:'clasica',name:'Esculpida clásica',description:'Filas SA en dos tonos y orbes en los pulgares.'},
  {id:'artesanal',name:'Artesanal',description:'DSA grafito, bordes con V y pulgares de mármol.'},
  {id:'gradiente',name:'Gradiente',description:'Una transición de grafito a cian atraviesa el teclado.'},
  {id:'aprendizaje',name:'Aprendizaje',description:'Letras y símbolos de capas para aprender el teclado.'},
  {id:'seda',name:'Seda minimal',description:'Un solo color sedoso con logos tono sobre tono.'}
];
export function makePreset(id, manifest) {
  const base={profile:'dsa',color:'#000000',finish:'matte',legend:'none',legendColor:'#00e5ff',lit:false,thumbVariant:'normal'};
  const accent={...base,profile:'flat',legend:'orb',lit:true};
  const zones={alpha:{...base},edge:{...accent},thumb:{...accent,legend:'v'}};
  if(id==='orbita') { for(const z of Object.values(zones)) Object.assign(z,{profile:'dsa',legend:'orb',lit:true}); zones.alpha.legend='none'; }
  if(id==='ergonomica') { zones.alpha.profile=['klp','mugika','low'].find(p=>manifest.profiles.some(x=>x.id===p&&!x.unavailable))||'low'; zones.edge.legend='v'; zones.thumb.legend='v'; }
  if(id==='clasica') { for(const z of Object.values(zones)) Object.assign(z,{profile:'sa',color:'#e1d9ca',legend:'none',lit:false}); Object.assign(zones.edge,{color:'#344a52'}); Object.assign(zones.thumb,{color:'#344a52',legend:'orb',legendColor:'#e1d9ca'}); }
  if(id==='artesanal') { Object.assign(zones.alpha,{profile:'dsa',color:'#2a2f36'}); Object.assign(zones.edge,{profile:'flat',color:'#2a2f36',legend:'v',lit:false}); Object.assign(zones.thumb,{profile:'flat',finish:'marble',legend:'none',lit:false}); }
  if(id==='gradiente') for(const z of Object.values(zones)) Object.assign(z,{profile:'dsa',legend:'none'});
  if(id==='aprendizaje') { Object.assign(zones.alpha,{color:'#26363c',legend:'letter',legendColor:'#f2f8f3'}); for(const z of [zones.edge,zones.thumb]) Object.assign(z,{color:'#19444c',legend:'none',lit:false}); }
  if(id==='seda') for(const z of Object.values(zones)) Object.assign(z,{profile:'dsa',color:'#4f7380',finish:'silk',legend:'orb',legendColor:'#4f7380',lit:false});
  return {preset:id,zones,size:'scaled',lights:true,lightColor:'#00e5ff',intensity:1,frontLegends:id==='aprendizaje',view:'editor'};
}
// Scene +Y is up; the cap's +Z maps to scene +Y after the -90° X tilt.
export function keySceneRotation(position) {
  return (Number.isFinite(position.rot) ? position.rot : 0) * Math.PI / 180;
}
export function normalizeCompare(ids) {
  const list=[]; for(const id of Array.isArray(ids)?ids:[]) if(PRESETS.some(p=>p.id===id)&&!list.includes(id)&&list.length<4)list.push(id);
  for(const p of PRESETS) if(list.length<2&&!list.includes(p.id))list.push(p.id);
  return list;
}
export function frontLegend(layout,p) {
  const layer=layout?.layers?.[p.side==='L'?5:4];
  const row=p.row==='thumb'?'th':({r1:'r0',r2:'r1',r3:'r2'}[p.row]);
  const index=p.row==='thumb'?(p.side==='R'?3:0)+p.col:(p.side==='R'?6:0)+p.col;
  const value=layer?.[row]?.[index];
  return typeof value==='string'?value:(value?.label||'');
}
const upstreamDefaults=[{id:'klp',name:'KLP Lame'},{id:'mugika',name:'Mugika'},{id:'simplemx',name:'Simple MX'}];
export async function loadManifests(fetcher=fetch) {
  let publicData=null, local=null;
  try { const response=await fetcher('../models/manifest.json'); if(response.ok)publicData=await response.json(); } catch {}
  const manifest=parseManifest(publicData);
  try { const response=await fetcher('../models/upstream/manifest.local.json'); if(response.ok)local=await response.json(); } catch {}
  if(local&&typeof local==='object') {
    const prefix=file=>typeof file==='string'&&!file.startsWith('/')&&!file.split('/').includes('..')?'upstream/'+file:null;
    const localProfiles=Array.isArray(local.profiles)?local.profiles:[];
    manifest.profiles=[...manifest.profiles.filter(p=>!localProfiles.some(l=>l.id===p.id)),...localProfiles.map(p=>({...p,local_only:true}))];
    manifest.models=[...manifest.models,...(Array.isArray(local.models)?local.models:[]).map(m=>({...m,body:prefix(m.body)}))];
    manifest.legends=[...manifest.legends,...(Array.isArray(local.legends)?local.legends:[]).map(l=>({...l,file:prefix(l.file),body:prefix(l.body)}))];
  }
  for(const p of upstreamDefaults) if(!manifest.profiles.some(x=>x.id===p.id))manifest.profiles.push({...p,local_only:true,unavailable:true});
  return manifest;
}
// Prefer the requested shape, then its scaled footprint, without selecting a
// different role or a homing model intended for another key.
export function selectModel(manifest, p, profile, thumbVariant='normal', footprint='scaled') {
  const candidates=manifest.models.filter(m=>m.profile===profile&&m.size===p.size&&(m.row===p.row||m.row==='any'));
  const homing=candidates.some(m=>m.variant_role==='homing'&&m.keys?.includes(p.key));
  const roles=homing?['homing',null]:p.row==='thumb'&&thumbVariant!=='normal'?[thumbVariant,null]:[null];
  for(const role of roles) {
    const matching=candidates.filter(m=>role ? m.variant_role===role && (role!=='homing'||m.keys?.includes(p.key)) : !m.variant_role);
    for(const mode of [footprint,'scaled',undefined,'original']) {
      const model=matching.find(m=>m.footprint===mode);
      if(model)return model;
    }
  }
  return undefined;
}
export function selectLegend(manifest,p,profile,legend,model) {
  if(!model)return undefined;
  return manifest.legends.find(l=>l.profile===profile&&l.size===p.size&&l.legend===legend&&(l.row===p.row||l.row==='any')&&(!l.key||l.key===p.key)&&(l.model_id?l.model_id===model.id:!model.local_only));
}
export function encodeHash(state) { return '#config=' + encodeURIComponent(JSON.stringify(state)); }
export function decodeHash(hash) {
  const params = new URLSearchParams(String(hash || '').replace(/^#/, ''));
  if (params.has('config')) { try { const value = JSON.parse(params.get('config')); return value && typeof value === 'object' && !Array.isArray(value) ? value : {}; } catch { return {}; } }
  const state = {}; for (const key of ['preset', 'view', 'size', 'camera']) if (params.has(key)) state[key] = params.get(key);
  if(params.has('thumb'))state.zones={thumb:{thumbVariant:params.get('thumb')}};
  return state;
}
export function fallbackManifest() {
  const positions = [], stagger = [.3,.3,.1,0,.1,.2];
  const rows = ['r1','r2','r3'];
  const labels = [['Tab','Q','W','E','R','T','Y','U','I','O','P','⌫'],['Ctrl','A','S','D','F','G','H','J','K','L','Ñ','´'],['⇧','Z','X','C','V','B','N','M',',','.','-','⇧']];
  for (let r=0;r<3;r++) for (let side=0;side<2;side++) for (let col=0;col<6;col++) positions.push({key:`${side?'R':'L'}${r}-${col}`,side:side?'R':'L',col,row:rows[r],x:side?10.6+col:col,y:r+stagger[side?5-col:col],size:'1u',zone:(!side&&col===0)||(side&&col===5)?'edge':'alpha',label:labels[r][side*6+col]});
  [{x:4,y:3.7},{x:5,y:3.7},{x:6,y:3.2,size:'1.5u'},{x:9.6,y:3.2,size:'1.5u'},{x:10.6,y:3.7},{x:11.6,y:3.7}].forEach((p,i)=>positions.push({...p,key:`${i<3?'L':'R'}3-${i%3}`,side:i<3?'L':'R',col:i%3,row:'thumb',size:p.size||'1u',zone:'thumb',label:['⌘','Nav','Espacio','Enter','Sistema','⌥'][i]}));
  return {version:1,profiles:profiles.map(p=>({...p})),models:[],legends:[],kit:[],positions};
}
export function boardOutline(manifest, side) {
  const points = manifest?.board?.outline?.[side];
  return Array.isArray(points) && points.length >= 4 && points.every(p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)) ? points : null;
}
export function parseManifest(value) {
  const fallback = fallbackManifest();
  if (!value || typeof value !== 'object' || Array.isArray(value)) return fallback;
  return {...fallback,...value,profiles:Array.isArray(value.profiles)&&value.profiles.length?value.profiles:fallback.profiles,models:Array.isArray(value.models)?value.models:[],legends:Array.isArray(value.legends)?value.legends:[],kit:Array.isArray(value.kit)?value.kit:[],positions:Array.isArray(value.positions)&&value.positions.length?value.positions:fallback.positions};
}
