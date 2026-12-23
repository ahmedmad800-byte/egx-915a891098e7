/* privacy_nostate.js — مفيش حالة محفظة منشورة (23 ديسمبر 2026).
   Run: node tests/privacy_nostate.js */
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
const found=[];
(function walk(d){fs.readdirSync(d,{withFileTypes:true}).forEach(e=>{const f=path.join(d,e.name);
 if(e.isDirectory()){if(e.name!=='.git')walk(f)}else if(e.name==='portfolio.json')found.push(path.relative(root,f))})})(root);
t('no state file in the tree',found.length===0,found);
t('no portfolio.json literal',html.indexOf('portfolio.json')<0);
const hexPaths=[...new Set((html.match(/p\/[a-f0-9]{24,}\//g)||[]))];
t('only the market-data path is printed (no state path)',hexPaths.every(x=>x==='p/7720a1c09b6aea13dc735626/'),hexPaths);
t('no state fetch',!/fetch\([^)]*portfolio/.test(html));
t('syncPull returns off without network',/function syncPull\(\)\{[\s\S]{0,400}status:'off'/.test(html));
t('export screen exists',html.indexOf('نسخة احتياطية JSON')>=0);
t('import path exists',/function adoptState\(ns\)/.test(html));
t('sync card says stopped',/function syncCard\(\)\{[\s\S]{0,400}متوقفة/.test(html));
console.log('----- '+(pass+fail)+' إجمالي · '+pass+' ناجح · '+fail+' فاشل');
if(fail)process.exitCode=1;
