/* add_gate_review.js - the add gate must read the review state, the suspended fair value and R/R (23 Dec 2026).
   Run: node tests/add_gate_review.js */
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const sw=fs.readFileSync(path.join(root,'sw.js'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
const K="push('rev','\u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0641\u062a\u0648\u062d\u0629 \u0623\u0648 \u0642\u064a\u0645\u0629 \u0639\u0627\u062f\u0644\u0629 \u0645\u0648\u0642\u0648\u0641\u0629 \u0623\u0648 \u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629 \u063a\u064a\u0631 \u0645\u062a\u0627\u062d'";
const i=html.indexOf(K);
t('1 rev condition exists in reinfConds', i>0);
const seg=i<0?'':html.slice(Math.max(0,i-900),i);
t('2 reads verdictWord', /verdictWord\(tk\)/.test(seg));
t('3 reads fvSuspended', /fvSuspended\(tk\)/.test(seg));
t('4 reads RRnet (independent blocker)', /x\.RRnet/.test(seg));
t('5 runs before failed/ok are computed', i>0 && html.indexOf("const failed=c.filter(z=>z.state==='failed'",i)>0);
t('6 card reads the same function', /reinfConds\(tk\)/.test(html.slice(html.indexOf('\u062d\u0627\u0644\u0629 \u0627\u0644\u062a\u0639\u0632\u064a\u0632')-400,html.indexOf('\u062d\u0627\u0644\u0629 \u0627\u0644\u062a\u0639\u0632\u064a\u0632')+200)));
t('7 card blocked text is Muse\'s exact string', html.indexOf('\u0627\u0644\u062a\u0639\u0632\u064a\u0632 \u0645\u0645\u0646\u0648\u0639 \u2014 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0641\u062a\u0648\u062d\u0629 / \u0627\u0644\u0639\u0627\u0626\u062f \u0625\u0644\u0649 \u0627\u0644\u0645\u062e\u0627\u0637\u0631\u0629 \u063a\u064a\u0631 \u0645\u062a\u0627\u062d')>0);
t('8 open text still present for the allowed state', html.indexOf('\u0627\u0644\u062a\u0639\u0632\u064a\u0632 \u0645\u0633\u0645\u0648\u062d \u2014 \u0634\u0631\u0648\u0637 \u0627\u0644\u062a\u0639\u0632\u064a\u0632 \u0643\u0644\u0647\u0627 \u0645\u062a\u062d\u0642\u0642\u0629')>0);
t('9 sw version 179', /const V='179',/.test(sw), (sw.match(/const V='(\d+)'/)||[])[1]);
console.log('----- '+(pass+fail)+' total . '+pass+' pass . '+fail+' fail');
if(fail)process.exitCode=1;
