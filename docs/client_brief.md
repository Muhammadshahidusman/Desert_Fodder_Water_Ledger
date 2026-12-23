# Client brief: a satellite water ledger for perennial fodder

## The need
Saudi Arabia bans perennial fodder, mainly alfalfa and Rhodes grass, on the sedimentary
shelf from 2026-11-16. These crops draw fossil groundwater all year. Ministries,
water utilities and agribusiness advisers need regional numbers:

* how many pivots are active;
* which ones grow perennial fodder;
* how much water they use;
* how that changes once the ban takes effect.

## What the ledger delivers
* **Pivot inventory, 2017 to 2026.** Active center pivots and their area each year, for
  Al Jawf, Tabuk, Hail and Wadi Ad-Dawasir.
* **Crop class per field-year.** Perennial fodder, seasonal crop or fallow.
* **Water volume.** Gross irrigation per region, class and year, in million m3 (mcm),
  with efficiency sensitivity at 0.75, 0.85 and 0.90.
* **Interactive app.** Results on a 5 km grid. It shows no single farm and names no
  owner.
* **Method and limits in writing.** Model card, validation tables and decision records.

## Key numbers (model estimates)

| Region | Water 2017 (mcm) | Water 2026 (mcm) | Change | Perennial share 2026 |
|---|---|---|---|---|
| Al Jawf | 1,778.6 | 1,063.3 | -40.2% | 69% |
| Tabuk | 390.0 | 211.0 | -45.9% | 73% |
| Hail | 834.5 | 477.2 | -42.8% | 70% |
| Wadi Ad-Dawasir | 1,073.6 | 732.3 | -31.8% | 77% |
| All 4 regions | 4,076.7 | 2,483.8 | -39.1% | 72% |

The 2026 season was mapped before the ban took effect. The decline is not a ban effect.

## How far to trust it
The models were trained and tested in Arizona and California, where open field-level
labels exist:

| Model | Test | Score | Target |
|---|---|---|---|
| Crop class | California county never seen in training, macro F1 | 0.869 | 0.80, met |
| Crop class | 2024 hold-out year, macro F1 | 0.939 | reported |
| Annual ET | error as a share of mean, by county | 13.7% to 16.5% | 15%, 1 of 3 met |
| Pivot detection | US F1 | 0.30 | 0.90, missed |

The pivot detector misses small pivots (under about 20 ha).

**No field-level ground truth exists for Saudi Arabia.** Saudi results are checked
against independent sources:

* **Fields of The World boundaries:** pivot agreement F1 0.605 to 0.726.
* **ESA WorldCereal 2021:** 76.2% to 90.0% of winter-cereal fields are not mapped as
  perennial.
* **Published Al Jawf figures:** 25% fewer fields than the published count, and
  0.47 against 1.1 million m3 of water per field. The volumes may therefore be low.

Treat the ledger as a trend and scale tool, not a meter.

## Engagement options
1. **Baseline ledger.** Current four regions, refreshed with the 2027 season to give the
   first post-ban comparison.
2. **Calibration.** Refit the ET model with local flux, meter or WaPOR data where a
   client can share it under agreement.
3. **New regions.** Extend to other GCC aquifer zones with the same open-data pipeline.

All inputs are open data. The code, tests and model card are public.

---

## ملخص باللغة العربية

**الهدف.** يُطبَّق في المملكة العربية السعودية حظر زراعة الأعلاف المعمّرة، مثل البرسيم
وحشيشة الرودس، على الرف الرسوبي ابتداءً من 16 نوفمبر 2026. يقدّم هذا المشروع سجلاً
إقليمياً للمياه يعتمد على بيانات الأقمار الصناعية المفتوحة فقط. يرصد المشروع المحاور
الزراعية الدائرية النشطة، ويصنّف كل حقل سنوياً إلى أعلاف معمّرة أو محصول موسمي أو أرض
بور، ثم يقدّر حجم مياه الري.

**النتائج الرئيسية (تقديرات نموذجية).** انخفض إجمالي مياه الري المقدَّرة في المناطق
الأربع، الجوف وتبوك وحائل ووادي الدواسر، من 4,076.7 مليون متر مكعب في عام 2017 إلى
2,483.8 مليون متر مكعب في عام 2026، أي بنسبة 39.1%. ما زالت الأعلاف المعمّرة تمثّل
72% من إجمالي عام 2026. رُصد موسم 2026 قبل بدء الحظر، لذلك لا يُعزى هذا الانخفاض إلى
الحظر.

**الموثوقية.** دُرِّبت النماذج واختُبرت في ولايتي أريزونا وكاليفورنيا، حيث تتوفر بيانات
حقلية مفتوحة. بلغت دقة تصنيف المحاصيل (macro F1) نسبة 0.869 في مقاطعة لم تُستخدم في
التدريب. **لا تتوفر بيانات تحقق ميدانية على مستوى الحقل في المملكة العربية السعودية.**
لذلك قورنت النتائج بمصادر مستقلة، منها حدود الحقول من مشروع Fields of The World وخرائط
WorldCereal والأرقام المنشورة لمنطقة الجوف. تشير هذه المقارنة إلى أن الأحجام المقدَّرة
قد تكون أقل من الواقع.

**الاستخدام.** يُستخدم السجل لتحليل إنتاجية المياه والاتجاهات على المستوى الإقليمي فقط.
تُعرض النتائج على شبكة بدقة 5 كم، ولا تُحدَّد أي مزرعة ولا يُذكر أي مالك.
