/* hold_selected_level.js - a broken stored stop stays the governing record until three closes above it,
   a recorded decision, or a higher qualifying level forms (Muse 24 Dec 2026).
   Run: node tests/hold_selected_level.js */
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
t('1 held variable declared next to v0', /let v=v0,held=null;/.test(html));
t('2 held requires an owned position and a stored stop', /if\(own&&isN\(so\)\)\{const sh=stopHist\(tk\)/.test(html));
t('3 three-closes-above test present', /hh\.slice\(-3\)\.filter\(x=>x\.c>so\)\.length/.test(html));
t('4 higher qualifying level cancels the hold', /const higher=isN\(c\.v\)&&c\.v>so;/.test(html));
t('5 hold overrides after the reject block', /if\(held!=null\)v=held;if\(useStored\)/.test(html));
t('6 result carries held', /return \{v,txt,stored:useStored,held:held\}/.test(html));
t('7 hold requires a dated level, not a seed', /const dated=!!\(lse&&lse\.ev!=='seed'&&lse\.d&&lse\.d!=='legacy'\);/.test(html));
t('8 broken text explains the hold', html.indexOf('\u0645\u0633\u062a\u0648\u0649 \u0645\u062d\u0641\u0648\u0638 \u0648\u0645\u0643\u0633\u0648\u0631')>0);
t('9 TSe takes a stored level only when it carries a date', html.indexOf("const TSe=p?(()=>{const so=storedStop(t),_sh=stopHist(t)")>0 && html.indexOf("_dt=!!(_lse&&_lse.ev!=='seed'&&_lse.d&&_lse.d!=='legacy')")>0);
t('10 the dateless seed stays in the ledger as a labelled record', html.indexOf('\u0633\u062c\u0644 \u062a\u0627\u0631\u064a\u062e\u064a: \u0645\u0633\u062a\u0648\u0649 \u0645\u062d\u0641\u0648\u0638 \u0628\u0644\u0627 \u062a\u0627\u0631\u064a\u062e')>0);
t('11 a confirmed break makes the word an obligatory review', html.indexOf("_brkNow)dec='\u0645\u0631\u0627\u062c\u0639\u0629 \u0625\u0644\u0632\u0627\u0645\u064a\u0629'")>0);
t('12 the word follows the break state, not a display flag', html.indexOf("const _ro=revOpen(t);return !!(_ro&&_ro.active)")>0);
t('13 the add gate blocks on a confirmed break on its own', html.indexOf("push('brk',")>0 && html.indexOf("'كسر مؤكد — التعزيز مقفول'")>0);
console.log('----- '+(pass+fail)+' total . '+pass+' pass . '+fail+' fail');
if(fail)process.exitCode=1;
