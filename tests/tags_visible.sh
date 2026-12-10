#!/usr/bin/env bash
# كل وسم في البيانات لازم يظهر على الشاشة (أو يغيب عمدًا لو معناه «الصف مرفوض»).
# الفحص بيقرأ DOM الشاشة الحقيقي، مش الكود.
set -u
cd "$(dirname "$0")/.."
PORT=8899
python3 -m http.server $PORT >/tmp/tags_srv.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
sleep 1
dom() { google-chrome --headless=new --disable-gpu --no-sandbox --virtual-time-budget=9000 \
  --dump-dom "http://127.0.0.1:$PORT/index.html#/stock/$1/fin" 2>/dev/null; }
pass=0; fail=0
chk() { # ticker  expected-text  want(present|absent)  label
  local d; d=$(dom "$1")
  local n; n=$(printf '%s' "$d" | grep -c -- "$2")
  if [ "$3" = present ] && [ "$n" -gt 0 ]; then pass=$((pass+1)); echo "PASS  $4"
  elif [ "$3" = absent ] && [ "$n" -eq 0 ]; then pass=$((pass+1)); echo "PASS  $4"
  else fail=$((fail+1)); echo "FAIL  $4  (وجدت $n مرة)"; fi
}
chk BONY "بنود غير تشغيلية متكررة" present "BONY: وسم recurring_non_operating ظاهر"
chk BONY "سلسلة غير صالحة" present "BONY: وسم السنة غير الصالحة ظاهر"
chk BONY "ملاحظات على الأرقام" present "BONY: ريندرر الملاحظات ظاهر"
chk MFPC "فيه بند غير متكرر" present "MFPC: وسم non_recurring ظاهر"
chk AMIA "سلسلة غير صالحة" present "AMIA: وسم السنة غير الصالحة ظاهر"
echo "----- $pass ناجح، $fail فاشل"
[ "$fail" -eq 0 ]
