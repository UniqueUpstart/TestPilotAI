import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';import {pathToFileURL} from 'node:url';
const req=createRequire(import.meta.url);const p=JSON.parse(fs.readFileSync(0,'utf8'));const rows=[];
const type=x=>x===null?'null':Array.isArray(x)?'array':typeof x;
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function match(a,e){const v=e.value;switch(e.kind){case'eq':return eq(a,v);case'approx':return typeof a!=='boolean'&&Number.isFinite(Number(a))&&Math.abs(Number(a)-v)<=Math.max(1e-13,1e-6*Math.max(Math.abs(Number(a)),Math.abs(v)));case'truthy':return !!a;case'falsy':return !a;case'contains':return a?.includes?.(v)??false;case'length':return a?.length===v;case'type':return type(a)===v;default:return false}}
for(const c of p.cases){let actual=null,expected=null,status='PASS',step=0,t=performance.now();try{
 const file=path.resolve(p.root,c.target);let mod;try{const r=req.resolve(file);delete req.cache[r];mod=req(r)}catch(e){if(e.code!=='ERR_REQUIRE_ESM')throw e;mod=await import(pathToFileURL(file).href+'?case='+c.id)}
 const refs={module:mod};
 for(const s of c.steps){step++;const o=s.op;if(o==='new')refs[s.as]=new mod[s.class](...(s.args??[]));else if(o==='set')refs[s.on][s.name]=s.value;else if(o==='call'){const v=await refs[s.on][s.name](...(s.args??[]));if(s.as)refs[s.as]=v}else if(o==='assert'){actual=s.name?refs[s.on][s.name]:refs[s.on];expected=s.expect;if(!match(actual,expected)){status='FAIL';break}}else if(o==='throws'||o==='throws_new'){expected={kind:'exception',value:s.error};try{if(o==='throws_new')new mod[s.class](...(s.args??[]));else await refs[s.on][s.name](...(s.args??[]));actual='no exception'}catch(e){actual=e.name}if(actual!==s.error){status='FAIL';break}}}
 }catch(e){status='ERROR';actual=e.name+': '+e.message}
 try{JSON.stringify(actual)}catch{actual=String(actual)}
 rows.push({id:c.id,status,actual:actual??null,expected,step,ms:Math.round((performance.now()-t)*1000)/1000})
}
console.log('\nTESTPILOT_RESULT '+JSON.stringify({rows,trace:{}}));
