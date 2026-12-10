# -*- coding: utf-8 -*-
"""قاعدة 9 ديسمبر 2026: التعزيز مقفول لما الشرط المالي مكسور أو فيه دليل تدهور،
وممنوع يظهر تعزيز وتقليل على نفس السهم. الباتش ده بيوصل نفس البوابة لكل الشاشات."""
import io

P = '/home/sandbox/egx/index.html'
s = io.open(P, encoding='utf-8').read()
done = []
errs = []


def rep(tag, old, new):
    global s
    c = s.count(old)
    if c != 1:
        errs.append('%s: %d occurrences' % (tag, c))
        return
    s = s.replace(old, new)
    done.append(tag)


# 1) بوابة التعزيز الموحّدة
old1 = "function addZoneRC(tk){const x=getRC()[tk]||{};return addZone(tk,{atr:x.tc&&x.tc.atr,target:x.target,res:x.plan&&x.plan.res,resN:x.plan&&x.plan.resN})}\n"
new1 = old1 + """
/* بوابة التعزيز الموحّدة (قاعدة أحمد، 9 ديسمبر 2026): التعزيز مقفول لما الشرط المالي مكسور أو فيه دليل تدهور،
   وممنوع يظهر تعزيز وتقليل على نفس السهم في نفس الوقت — التقليل هو اللي يظهر والتعزيز يتشال.
   كل شاشة بتعرض تعزيز (كارت الخطة، شروط التعزيز، الاقتراح، تنبيه النزلة) لازم تمر من هنا. */
function reinfGate(tk){
 const az=addZoneRC(tk);
 if(!az||az.na)return {az:az||null,ok:false,closed:true,hidePrice:true,price:null,code:'na',why:'مفيش مركز في السهم'};
 const x=getRC()[tk]||{},dec=x.dec,f=az.fund||{};
 const num=(()=>{const o=[];
  if(f.state==='failed'){if(f.breaks&&f.breaks.length)o.push.apply(o,f.breaks);else o.push('الإيرادات '+(f.rev!=null?fmt(f.rev*100,1)+'%':'مش متاحة من آخر إفصاح'))}
  else if(f.state==='review'&&f.review&&f.review.length)o.push(f.review[0]);
  return o.join(' · ')})();
 const reduced=(dec==='بيع'||dec==='تقليل');
 let reco=null;try{reco=revReco(tk)}catch(e){reco=null}
 const recoCut=!!(reco&&(reco.v==='تقليل'||reco.v==='خروج'));
 if(reduced||recoCut){
  const dl=reduced?('القرار الشغال على السهم '+(dec==='بيع'?'بيع':'تقليل')):('توصية المراجعة '+(reco.v==='خروج'?'خروج':'تقليل')+(reco.why&&reco.why[0]?' — '+reco.why[0]:''));
  return {az,ok:false,closed:true,hidePrice:true,price:null,code:'dec',
   why:'مش مطروح — '+dl+(num?' · مقفول ماليًا: '+num:'')};
 }
 if(f.state!=='met')return {az,ok:false,closed:true,hidePrice:false,price:az.top,
  code:(f.state==='failed'?'fund':(f.state==='review'?'deter':'fundunk')),
  why:'مقفول: '+(num||'الشرط المالي مش متحقق')};
 if(az.state==='review')return {az,ok:false,closed:true,hidePrice:false,price:az.top,code:'zone',why:'السعر عند الدعم القوي — التعزيز متوقف والمراجعة مطلوبة'};
 if(az.state==='broken')return {az,ok:false,closed:true,hidePrice:false,price:az.top,code:'zone',why:'كسر مؤكد تحت المنطقة'};
 if(az.state==='above')return {az,ok:false,closed:true,hidePrice:false,price:az.top,code:'zone',why:'السعر فوق المنطقة'};
 return {az,ok:!!az.ok,closed:!az.ok,hidePrice:false,price:az.top,code:az.ok?'open':'closed',why:az.ok?'':'التعزيز مش متحقق'};
}
"""
rep('1-gate', old1, new1)

# 2) سبب القفل بالأرقام في addZone
rep('2-azfailed',
    " if(fund.state!=='met')failed.push('الأساسيات');",
    " if(fund.state!=='met')failed.push('الأساسيات: '+(fund.state==='failed'&&fund.breaks&&fund.breaks.length?fund.breaks.join(' · '):(fund.state==='review'&&fund.review&&fund.review.length?fund.review[0]:'الشرط المالي مش متحقق')));")

# 3) الإجراء التنفيذي: تعزيز موقوف لو توصية المراجعة تقليل/خروج
old3 = "return Object.assign(base,{act:'موقوف: '+w0,cls:'n',detail:''})}}"
new3 = ("return Object.assign(base,{act:'موقوف: '+w0,cls:'n',detail:''})}\n"
        "  let rv0=null;try{rv0=revReco(tk)}catch(e){rv0=null}\n"
        "  if(rv0&&(rv0.v==='تقليل'||rv0.v==='خروج'))return Object.assign(base,{act:'موقوف: توصية المراجعة '+(rv0.v==='خروج'?'خروج':'تقليل')+(rv0.why&&rv0.why[0]?' — '+rv0.why[0]:''),cls:'n',detail:'ممنوع تعزيز وتقليل على نفس السهم في نفس الوقت (قاعدة 9 ديسمبر 2026): التقليل هو اللي يظهر.'})}")
rep('3-exec', old3, new3)

# 4) كارت الخطة
rep('4a-decl', " if(own){const az=addZoneRC(tk),t=stopFor(tk);",
    " if(own){const az=addZoneRC(tk),t=stopFor(tk),gt=reinfGate(tk);")

a = s.find("_lbl=_st==='open'?")
b = s.find("_c=_st==='open'?'var(--g)':_st==='above'?'var(--neu)':'var(--am)';", a)
if a < 0 or b < 0:
    errs.append('4b-lbl: markers not found %d %d' % (a, b))
else:
    b += len("_c=_st==='open'?'var(--g)':_st==='above'?'var(--neu)':'var(--am)';")
    inner = s[a + len("_lbl="):s.find(",_c=_st==='open'?", a)]
    newlbl = ("const _lbl=gt.closed?gt.why:(" + inner + "),"
              "_c=gt.closed?(gt.code==='dec'?'var(--neu)':'var(--am)'):(_st==='open'?'var(--g)':_st==='above'?'var(--neu)':'var(--am)');")
    s = s[:a] + newlbl + s[b:]
    done.append('4b-lbl')

# 4c) صف سعر التعزيز: الرقم يتشال لما القرار تقليل/بيع
a = s.find("   h+=row('سعر التعزيز',f(_top)+")
if a < 0:
    errs.append('4c-row: marker not found')
else:
    e = s.find(",'var(--bl)')}", a)
    if e < 0:
        errs.append('4c-row: end not found')
    else:
        e += len(",'var(--bl)')}")
        oldrow = s[a:e]
        tail = oldrow[oldrow.find("Math.round(CF.P.boost*100)"):]
        newrow = ("   if(gt.hidePrice)h+=row('سعر التعزيز','<b style=\"color:var(--neu)\">مش مطروح</b>',gt.why+' · مفيش رقم تعزيز على الكارت لحد ما القرار يتغيّر','var(--neu)');\n"
                  "   else h+=row('سعر التعزيز',f(_top)+" + tail[:-len(",'var(--bl)')}")] + ",gt.closed?'var(--neu)':'var(--bl)')}")
        s = s[:a] + newrow + s[e:]
        done.append('4c-row')

# 5) تنبيه «استنى قبل التعزيز» يظهر بس لما التعزيز مطروح
rep('5a-shock', "${h}${own&&(pl.reinf!=null||pl.unc)?shockNote(tk):''}</div>`}",
    "${h}${own&&(pl.reinf!=null||pl.unc)&&GT0&&GT0.show?shockNote(tk):''}</div>`}")
rep('5b-gt0', " let h='';\n const zs0=stopStatus(tk)",
    " let h='';const GT0=own?reinfGate(tk):null;\n const zs0=stopStatus(tk)")

# 6) بانر شروط التعزيز
rep('6a-bS', "   const bS=(g.state==='open')?(g.ok?'open':'closed'):g.state;",
    "   const gt1=(()=>{try{return reinfGate(tk)}catch(e){return null}})();\n   const bS=(gt1&&gt1.hidePrice)?'nop':((g.state==='open')?(g.ok?'open':'closed'):g.state);")
rep('6b-bcol', "[bS]||stCol('unknown');",
    "[bS]||stCol('unknown');")
rep('6c-bT', "above:'التعزيز مقفول'}[bS]||'—';",
    "above:'التعزيز مقفول',nop:'التعزيز مش مطروح'}[bS]||'—';")
rep('6d-bcol2', "const bcol={open:stCol('met'),review:'var(--am)',broken:stCol('failed'),closed:stCol('unknown'),above:stCol('unknown')}",
    "const bcol={open:stCol('met'),review:'var(--am)',broken:stCol('failed'),closed:stCol('unknown'),above:stCol('unknown'),nop:'var(--neu)'}")
rep('6e-why', "    +(bL3?'<div style=\"font-size:11.5px;margin-top:3px;opacity:.95\">'+bL3+'</div>':'')+'</div>';",
    "    +(bL3?'<div style=\"font-size:11.5px;margin-top:3px;opacity:.95\">'+bL3+'</div>':'')\n    +((gt1&&gt1.closed&&gt1.why)?'<div style=\"font-size:12px;margin-top:4px;font-weight:600\">'+L(gt1.why)+'</div>':'')+'</div>';")

print('ERR' if errs else 'OK', errs, done)
if not errs:
    io.open(P, 'w', encoding='utf-8').write(s)
