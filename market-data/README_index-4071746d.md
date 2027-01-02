# أرشيف بيانات السوق المصري — فهرس

آخر تحديث: ٢/١/٢٠٢٧ · كل الملفات CSV بترميز UTF-8 · كل صف فيه المصدر وتاريخه والنافذة وحالة التحقق.

## 01_market_universe_263.csv — كون السوق
٢٦٣ صف = كل صفوف نشرة EGX 56097 (السوق الرئيسي). **مش داخل فيها NILEX.**
الأعمدة: seq (رقم الصف في النشرة) · name_bulletin_en · name_ar_market · ticker · sector_egx_en · status_31dec2026 · match_confidence · source · source_date · source_url.
**حالة الربط:** ٢٥٨ من ٢٦٣ لهم تيكر (١٧٠ مطابقة تلقائية ١.٠٠ · ٤٤ مطابقة يدوية · ٣٩ بين ٠.٨٠ و٠.٩٩) · ٥ صفوف مش أسهم عادية (شهادة صندوق أودين كاسب · حقوق لوتس · حقوق كورا · Paper Middle East/Simo · MNT Tech Holding) ومسجلين «—».
**مصدر التيكرات:** TradingView scanner (أسماء إنجليزية) + market.json (أسماء عربية وتيكرات من لقطة EGX للسوق) — **مش قائمة رموز رسمية من EGX**، لأن موقع EGX بيرفض السحب المباشر.
**صف محتاج تأكيد:** seq 71 «El Ahli Investment and Development» → BIDI (مطابقة ٠.٨٦؛ المرشح التاني AFDI).
**تحذير:** TradingView بيرجع ٢٩٩ رمز EGX — منهم رموز قديمة/موقوفة مش في النشرة (Alexandria Cement · Suez Cement · Tourah Cement). **متضافهمش للسوق.**

## 02_bulletin_56097_pe.csv — لقطة النشرة
الأعمدة: seq · name_bulletin_en · ticker · pe_printed · sector_pe_published · profit_window_end · exclusion_reason · source · source_date · source_url · window.
المكرر المطبوع = سعر إقفال ٢٤/١١/٢٠٢٦ ÷ ربح الفترة المنتهية في profit_window_end (مكتوبة لكل شركة). ١٥٨ بمكرر داخل المدى (١–١٠٠] و١٠٥ مستبعدين بسبب مكتوب في exclusion_reason.
**نافذة قديمة (٣١/١٢/٢٠٢٤):** LCSW · KZPC · RUBX · DGTZ.

## 03_peer_groups_activity.csv — مجموعات النظراء
الأعمدة: origin (السهم) · group (النشاط أو NARROW) · member_name · ticker · pe_24nov2026 · profit_window · status · note.
النسخة الكاملة بالوسيط والأحكام في رسالة «نظراء العشرة».

## 04_market_prices_daily.csv + 04b_market_prices_meta.csv — تاريخ الأسعار
المصدر الواحد: Mubasher chartData (عام بدون تسجيل دخول) · https://www.mubasher.info/api/v1/tadawuly/companyPrices/chartData?symbol=TICKER · سُحب ٢/١/٢٠٢٧.
الأعمدة (اليومي): ticker · date · close_egp · source · source_url · pulled_at.
الأعمدة (الميتا): ticker · name_ar · sessions · first_date · last_date · status · note · source · source_url.
**النتيجة:** ٢٦١ تيكر عندهم بيانات · ٢٥٢ بأكثر من ١٢٦ جلسة · ٣٨ تيكر رجعوا فاضي (موقوفين/مفيش تداول) ومسجلين بسببهم في الميتا.

## 05_market_equity.csv — حقوق الملكية
الأعمدة: ticker · name_en_tv · equity_latest_quarter_egp · equity_latest_fy_egp · total_assets_fq_egp · shares_outstanding · status · note · source · source_date · source_url.
**حالة التحقق: رقم مورّد (TradingView) — لم يُتحقق مقابل البيان المطبوع لأي شركة خارج الـ٣٢.** ١٩٤ من ٢٩٩ عندهم حقوق ملكية ربعية و١١٦ سنوية. لازم قبل أي استخدام في P/B: مطابقة عيّنة مع المطبوع.

## 06_ebit_ocf_capex_8.csv — EBIT/OCF/capex للتمانِية
الأعمدة: ticker · period_from · period_to · ebit · ebit_basis · ocf · capex · page_is · page_cf · file · status.
مصدره القوائم المطبوعة (PDF) — التفاصيل في source_log.md ورسائل الـ٨ أسهم. الحالات: PHDC/CPCI/AMOC مقفولين · ORWE ناقص EBIT · EGAL EBIT معلّق · MPCI ناقص · MILS مفيش قائمة تدفقات · CIRA تدفقات ٩ شهور بس.

## 07_market_snapshot_tv.csv — لقطة السوق من TradingView
الأعمدة: ticker · name_en_tv · sector_tv · close_egp · market_cap_egp · pe_ttm · eps_ttm · shares_outstanding · equity_fq · equity_fy · total_assets_fq · source · source_date · source_url.
لقطة ٢/١/٢٠٢٧ لـ٢٩٩ رمز. **لقطة مورّد، مش مطبوعة** — تستخدم للمقارنة والفرز، مش كرقم نهائي في التطبيق.

## الناقص المعروف
1. قائمة رموز رسمية من EGX (الربط الحالي غير رسمي) — ٥ صفوف بدون تيكر + صف واحد يحتاج تأكيد.
2. حقوق ملكية من القوائم المطبوعة لكل السوق (المتوفر حاليًا مورّد فقط).
3. تواريخ نشر القوائم لكل شركة (مطلوبة لجدول المكرر التاريخي) — مش موجودة في أي مصدر عندي لحد الآن.
