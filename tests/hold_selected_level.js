/* hold_selected_level.js — rewritten 24/12. The previous version encoded the rule that a broken stored stop
   stays the governing record. The ladder now governs, so that rule is gone on purpose: a recorded stop no longer
   raises or holds the governing stop, and a break it suffered is kept as a dated record instead of live state.
   This file keeps its name so the change of behaviour is visible in the test that used to assert the opposite.
   Run: node tests/hold_selected_level.js */
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
t('1 the stored level no longer governs the card stop',html.indexOf('useStored=false,v0=c.v')>0);
t('2 no held override survives in stopFor',html.indexOf('if(held!=null)v=held;')<0);
t('3 the decision stop is the same field as the card stop',html.indexOf('const TSe=TS0;')>0);
t('4 the decision stop no longer reads the stored level',html.indexOf('const TSe=p?(()=>{const so=storedStop(t)')<0);
t('5 a break is kept as a dated record',html.indexOf('function breakRecord(tk)')>0);
t('6 the record carries the stop that was in force',html.indexOf('stop:stop,stopDate:last.d')>0);
t('7 the record carries the size of the break',html.indexOf('size:stop-brk.c,pct:(brk.c/stop-1)*100')>0);
t('8 the record says why the stop left the governing set',html.indexOf('السلّم بقى مصدر الوقف الحاكم')>0);
t('9 the record is rendered on the stop row',html.indexOf('body+=breakRecordLine(tk,f);')>0);
t('10 a dateless seed is still never a stop',html.indexOf("if(!(last.d&&last.d!=='legacy'))return null;")>0);
t('11 the seed stays in the ledger as a labelled record',html.indexOf('سجل تاريخي: مستوى محفوظ بلا تاريخ')>0);
t('12 a confirmed break still makes the word an obligatory review',html.indexOf("_brkNow)dec='مراجعة إلزامية'")>0);
t('13 the add gate still blocks on a confirmed break on its own',html.indexOf("push('brk',")>0);
console.log('----- '+(pass+fail)+' total . '+pass+' pass . '+fail+' fail');
if(fail)process.exitCode=1;
