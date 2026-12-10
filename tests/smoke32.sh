#!/usr/bin/env bash
# سموك على الـ32: كل شاشة سهم بتفتح وبتطلع أرقامها، مش blank ومش error.
set -u
cd "$(dirname "$0")/.."
PORT=8897
python3 -m http.server $PORT >/tmp/smoke_srv.log 2>&1 & SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
sleep 1
TICKERS=$(python3 -c "
import json,csv
rows=list(csv.DictReader(open('/downloads/quarterly_series_canonical_v19-b0b08d48.csv',encoding='utf-8-sig')))
print(' '.join(sorted({r['ticker'] for r in rows})))")
ok=0; bad=0
for t in $TICKERS; do
  d=$(google-chrome --headless=new --disable-gpu --no-sandbox --virtual-time-budget=6000 \
      --dump-dom "http://127.0.0.1:$PORT/index.html#/stock/$t/fin" 2>/dev/null)
  if printf '%s' "$d" | grep -q 'الدرجة المالية' && ! printf '%s' "$d" | grep -qi 'Uncaught\|undefined is not'; then
    ok=$((ok+1))
  else
    bad=$((bad+1)); echo "FAIL $t"
  fi
done
echo "----- $ok شاشة سليمة، $bad فاشلة من $((ok+bad))"
[ "$bad" -eq 0 ]
