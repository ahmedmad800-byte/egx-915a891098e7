# -*- coding: utf-8 -*-
"""قراءتين لكل سهم (قرار أحمد، 9 ديسمبر 2026):
   الفترة الأطول = حالة الشركة (بتشغّل شروط البيع زي ما هي، مش بتتغير)،
   وآخر ربع مقابل نفس الربع من السنة اللي فاتت = الاتجاه + فلاج «انقلاب في آخر ربع».
   الفلاج مراجعة معلّمة، مش بيع، ومش بيغيّر الخمس شروط."""
import io

P = '/home/sandbox/egx/index.html'
s = io.open(P, encoding='utf-8').read()
done, errs = [], []


def rep(tag, old, new):
    global s
    c = s.count(old)
    if c != 1:
        errs.append('%s: %d occurrences' % (tag, c))
        return
    s = s.replace(old, new)
    done.append(tag)


# 1) تحميل ملف الأرباع
rep('load',
    "try{const r4=await fetch('p/7720a1c09b6aea13dc735626/op_gate.json',{cache:'no-store'});if(r4.ok)window.OPGATE=await r4.json()}catch(e4){}",
    "try{const r4=await fetch('p/7720a1c09b6aea13dc735626/op_gate.json',{cache:'no-store'});if(r4.ok)window.OPGATE=await r4.json()}catch(e4){}\n  try{const r5=await fetch('p/7720a1c09b6aea13dc735626/quarterly_all.json',{cache:'no-store'});if(r5.ok)window.QALL=await r5.json()}catch(e5){}")

# 2) قراءة الربع + الفلاج
anchor = "function addZone(tk,ctx){"
code = """/* ===== قراءتين لكل سهم (قرار أحمد، 9 ديسمبر 2026) =====
   الفترة الأطول المتاحة (9 شهور أو سنة) = «حالة الشركة»، وهي اللي بتشغّل الخمس شروط بتاعة البيع زي ما هي.
   آخر ربع مقابل نفس الربع من السنة اللي فاتت = «الاتجاه».
   فلاج «انقلاب في آخر ربع» = الربح التشغيلي نازل 25% أو أكتر، والهامش (مجمل أو تشغيلي) مضغوط 20% أو أكتر،
   والإيراد مش نازل. صافي الربح مش داخل في الشرط. الفلاج بيفتح مراجعة معلّمة، مش بيع، ومش بيغيّر الخمس شروط. */
const QF={op:-0.25,margin:-0.20};
function qRead(tk){
 const Q=window.QALL&&window.QALL[tk];
 if(!Q||!Q.periods)return {na:true,why:'مفيش بيانات ربعية للسهم'};
 const ps=Q.periods.filter(p=>p&&p.months===3&&p.period_end).slice().sort((a,b)=>a.period_end<b.period_end?-1:1);
 if(!ps.length)return {na:true,why:'مفيش أرباع 3 شهور'};
 const q=ps[ps.length-1],idx=ps.indexOf(q),prev=idx>0?ps[idx-1]:null;
 const y=String(q.period_end).slice(0,4),md=String(q.period_end).slice(4);
 const ly=ps.find(p=>p.period_end===(String(+y-1)+md))||null;
 const V=(p,k)=>{const it=p&&p.key_items&&p.key_items[k];return (it&&isN(it.value))?it.value:null};
 const CU=(p,k)=>{const it=p&&p.key_items&&p.key_items[k];return (it&&isN(it.cumulative_to_period))?it.cumulative_to_period:null};
 const CB=(p,k)=>{const it=p&&p.key_items&&p.key_items[k];return (it&&isN(it.cumulative_before_period))?it.cumulative_before_period:null};
 const rev=V(q,'revenue'),gp=V(q,'gross_profit'),op=V(q,'operating_profit'),ni=V(q,'net_income');
 const revL=V(ly,'revenue'),gpL=V(ly,'gross_profit'),opL=V(ly,'operating_profit'),niL=V(ly,'net_income');
 const drop=['revenue','gross_profit','operating_profit'].filter(k=>{const c=CU(q,k),b=CB(q,k);return c!=null&&b!=null&&c<b});
 const defect=(rev!=null&&rev<0)||drop.length>0;
 const pct=(a,b)=>(a==null||b==null||b<=0)?null:a/b-1;
 const revC=pct(rev,revL),opC=pct(op,opL),niC=pct(ni,niL);
 const gmQ=(gp!=null&&rev)?gp/rev:null,gmL=(gpL!=null&&revL)?gpL/revL:null;
 const omQ=(op!=null&&rev)?op/rev:null,omL=(opL!=null&&revL)?opL/revL:null;
 const gmC=(gmQ!=null&&gmL&&gmL>0)?gmQ/gmL-1:null,omC=(omQ!=null&&omL&&omL>0)?omQ/omL-1:null;
 const qn=Math.ceil(+md.slice(1,3)/3);
 const lab=qn+'Q-'+y+(ly?(' مقابل '+qn+'Q-'+(+y-1)):'');
 const on=!defect&&revC!=null&&opC!=null&&revC>=0&&opC<=QF.op&&((gmC!=null&&gmC<=QF.margin)||(omC!=null&&omC<=QF.margin));
 return {na:false,lab,period:q.period_end,status:q.status,ly:!!ly,rev,revL,gp,gpL,op,opL,ni,niL,
  revC,opC,niC,gmQ,gmL,gmC,omQ,omL,omC,defect,drop,on};
}
function qFlag(tk){try{const r=qRead(tk);return (!r.na&&r.on)?r:null}catch(e){return null}}
function _qp(x,d){return x==null?'—':((x>=0?'+':'')+fmt(x*100,d==null?1:d)+'%')}
function _qm(x){return x==null?'—':fmt(x*100,1)+'%'}
function qLine(tk){
 const r=qRead(tk);
 if(r.na)return '';
 const wrap=t=>'<div style="margin-top:6px;padding:8px;border:1px solid var(--line);border-radius:10px"><div class="mut" style="font-size:11.5px;line-height:1.85">'+t+'</div></div>';
 if(r.defect){const k=r.drop[0]||'revenue';const nm={revenue:'الإيراد',gross_profit:'مجمل الربح',operating_profit:'التشغيلي'}[k];
  return wrap('<b style="color:var(--am)">آخر ربع ('+L(r.lab)+'): بيانات الربع متعارضة</b> — التراكمي في '+L(nm)+' نزل عن الربع اللي قبله، فالفرق بيطلع سالب. مفيش نسبة ولا فلاج من الربع ده، والمصدر أو التحويل محتاج تصحيح.<br><span style="font-size:10.5px">حالة الشركة لسه على الفترة الأطول فوق.</span>');}
 if(!r.ly)return wrap('<b>آخر ربع ('+L(r.lab)+')</b>: مفيش ربع موازي في السنة اللي فاتت، فمفيش قراءة اتجاه.<br><span style="font-size:10.5px">حالة الشركة لسه على الفترة الأطول فوق.</span>');
 const fl=r.on?' <span class="chip" style="background:var(--am);color:#fff;font-size:10px">انقلاب في آخر ربع</span>':'';
 const t='<b>آخر ربع ('+L(r.lab)+')</b>'+fl+' — الإيراد '+L(_qp(r.revC))+' · الهامش المجمل '+L(_qm(r.gmL))+' ← '+L(_qm(r.gmQ))+' ('+L(_qp(r.gmC))+') · التشغيلي '+L(_qp(r.opC))+' · صافي الربح '+L(_qp(r.niC))
  +'<br><span style="font-size:10.5px">قراءة اتجاه بس. حالة الشركة على الفترة الأطول فوق، والشروط الخمسة ما اتغيرتش'+(r.on?'، والفلاج مراجعة معلّمة مش بيع':'')+'.</span>';
 return wrap(t);
}
function qFlagLine(tk){const r=qFlag(tk);if(!r)return '';
 return '<div style="margin:6px 0;padding:9px;border:1px solid var(--am);border-radius:10px"><b class="am">مراجعة معلّمة: انقلاب في آخر ربع</b>'
 +'<div class="mut" style="font-size:11.5px;line-height:1.75;margin-top:3px">'+L(r.lab)+': التشغيلي '+L(_qp(r.opC))+' · الهامش المجمل '+L(_qm(r.gmL))+' ← '+L(_qm(r.gmQ))+' ('+L(_qp(r.gmC))+') · الإيراد '+L(_qp(r.revC))+' · صافي الربح '+L(_qp(r.niC))+'</div>'
 +'<div class="mut" style="font-size:10.5px;line-height:1.6;margin-top:3px">علامة اتجاه، مش بيع، ومش بتغيّر الخمس شروط. الفترة الأطول (حالة الشركة) هي اللي بتشغّلها زي ما هي.</div></div>';
}
"""
rep('qfunc', anchor, code + anchor)

# 3) سطر «آخر ربع» جوه كارت الأداء المالي، جنب قراءة الفترة الأطول
old3 = "  +h+rn\n  +(NOCMP?"
new3 = "  +h+rn+qLine(tk)\n  +(NOCMP?"
rep('card', old3, new3)

# 4) العلامة على كارت المراجعة
rep('revcard', "${reviewLevelLine(tk)}<div class=\"mut\" style=\"font-size:11.5px\">البنود الستة متجاوب عليها",
    "${reviewLevelLine(tk)}${qFlagLine(tk)}<div class=\"mut\" style=\"font-size:11.5px\">البنود الستة متجاوب عليها")

# 5) العلامة في قائمة المراجعة
old5 = " const miss=rows.filter(r=>r[2].active&&(r[2].missing||r[2].reopened)).length;"
new5 = (" const miss=rows.filter(r=>r[2].active&&(r[2].missing||r[2].reopened)).length;\n"
        " const qf=owned().filter(t=>qFlag(t));")
rep('list1', old5, new5)
old6 = " <div class=\"mut\">مراجعة إلزامية عند خسارة"
new6 = (" ${qf.length?'<div style=\"margin:2px 0 8px;padding:8px;border:1px solid var(--am);border-radius:10px\"><b class=\"am\">مراجعة معلّمة: انقلاب في آخر ربع</b><div class=\"mut\" style=\"font-size:11.5px;line-height:1.7\">'+L(qf.join(' · '))+' — علامة اتجاه، مش بيع، ومش بتغيّر الخمس شروط.</div></div>':''}\n"
        " <div class=\"mut\">مراجعة إلزامية عند خسارة")
rep('list2', old6, new6)

print('ERR' if errs else 'OK', errs, done)
if not errs:
    io.open(P, 'w', encoding='utf-8').write(s)
