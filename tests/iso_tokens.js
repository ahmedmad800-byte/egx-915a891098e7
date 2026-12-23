/* iso_tokens.js — permanent test for the bidi isolation rule (10 Dec 2026).
   Run from the repo root:   node tests/iso_tokens.js

   The bug it guards: «3Q-2026» inside an Arabic sentence was split into «2026-Q» + «3»,
   the parenthesis closed in the wrong place, and a lone «/» showed up first. The cause was
   not formatting: the whole Arabic label was wrapped in an LTR isolate (L()), and the tokens
   inside it were never isolated as units.

   Asserted:
     1  a Latin/digit token that contains a hyphen stays one unit (3Q-2026, 9M-2026, 2026-09-30)
     2  a date with slashes stays one unit (30/09/2026)
     3  a number with thousands separators stays one unit
     4  a signed percentage stays one unit (the minus sign must not land after the number)
     5  no alphanumeric character is left outside a bdi in a mixed Arabic sentence
     6  HTML tags pass through untouched (the isolator is applied to already-built HTML)
     7  L() no longer forces LTR on a string that contains Arabic; it still does for pure numbers
*/
const fs=require('fs'),path=require('path');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..');
const src=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');

const fnSrc=src.match(/function numIso\(t\)\{[\s\S]*?\n\}/);
const lSrc=src.match(/const L=t=>[^\n]*/);
if(!fnSrc)throw new Error('numIso not found in index.html');
if(!lSrc)throw new Error('L not found in index.html');
const numIso=new Function(fnSrc[0]+';return numIso;')();
const L=new Function('numIso','return ('+lSrc[0].replace(/^const L=/,'').replace(/;$/,'')+');')(numIso);

let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const units=s=>(s.match(/<bdi[^>]*>([\s\S]*?)<\/bdi>/g)||[]).map(x=>x.replace(/<[^>]*>/g,''));
const bare=s=>s.replace(/<bdi[^>]*>[\s\S]*?<\/bdi>/g,'§').replace(/<[^>]*>/g,'');

/* 1 — hyphenated tokens */
ok('3Q-2026 is one unit',units(numIso('مبرشر: 3Q-2026 / 3Q-2025')).includes('3Q-2026'),units(numIso('مبرشر: 3Q-2026 / 3Q-2025')));
ok('3Q-2025 is one unit',units(numIso('مبرشر: 3Q-2026 / 3Q-2025')).includes('3Q-2025'),units(numIso('مبرشر: 3Q-2026 / 3Q-2025')));
ok('9M-2026 is one unit',units(numIso('9M-2026 و 12M2025')).includes('9M-2026'),units(numIso('9M-2026 و 12M2025')));
ok('2026-09-30 is one unit',units(numIso('الفترة 2026-09-30 نهاية')).includes('2026-09-30'),units(numIso('الفترة 2026-09-30 نهاية')));
/* 2 — slashed dates */
ok('30/09/2026 is one unit',units(numIso('الربع المنتهي 30/09/2026 مقابل 30/09/2025')).includes('30/09/2026'),units(numIso('الربع المنتهي 30/09/2026 مقابل 30/09/2025')));
ok('two dates stay two units',units(numIso('30/09/2026 مقابل 30/09/2025')).length===2,units(numIso('30/09/2026 مقابل 30/09/2025')));
/* 3 — thousands separators */
ok('1,255,441,953 is one unit',units(numIso('6 أشهر 2026 = 1,255,441,953')).includes('1,255,441,953'),units(numIso('6 أشهر 2026 = 1,255,441,953')));
/* 4 — signed percentage */
ok('−70.5% keeps its sign inside',units(numIso('التشغيلي −70.5%')).includes('−70.5%'),units(numIso('التشغيلي −70.5%')));
ok('+24.7% keeps its sign inside',units(numIso('الإيراد +24.7%')).includes('+24.7%'),units(numIso('الإيراد +24.7%')));
/* 5 — nothing alphanumeric left outside an isolate */
['مبرشر: 3Q-2026 / 3Q-2025','الربع المنتهي 30/09/2026 مقابل 30/09/2025 · مبرشر: 3Q-2026 / 3Q-2025',
 'الهامش المجمل 77.7% ← 79.2% (+1.9%)','آخر 12 شهر حتى 2026-09-30','صافي 1,042.24 مليون · 81% من الربح']
 .forEach(s=>ok('no bare token in: '+s,!/[A-Za-z0-9\u0660-\u0669]/.test(bare(numIso(s))),bare(numIso(s))));
/* 6 — HTML untouched */
ok('HTML tags pass through',numIso('<b>الإيراد</b> +24.7%').indexOf('<b>')===0,numIso('<b>الإيراد</b> +24.7%'));
ok('attribute values untouched',/^<span class="l">/.test(numIso('<span class="l">5</span>')),numIso('<span class="l">5</span>'));
/* 7 — L() direction */
ok('L() does not force LTR on Arabic',L('آخر ربع 3Q-2026').indexOf('class="l"')===-1,L('آخر ربع 3Q-2026'));
ok('L() isolates the token instead',units(L('آخر ربع 3Q-2026')).includes('3Q-2026'),L('آخر ربع 3Q-2026'));
ok('L() still isolates a pure number',L('317.12').indexOf('class="l"')>-1,L('317.12'));
ok('L() handles null',L(null)==='<span class="l"></span>',L(null));

console.log((fails?'FAILED  ':'OK  ')+pass+'/'+(pass+fails));
process.exit(fails?1:0);
