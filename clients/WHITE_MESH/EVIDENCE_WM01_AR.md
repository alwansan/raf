# WM01 — سجل الدفعة الأولى: Rank2 / LOD1

## هوية المراجع وحدود الدليل
- GT base: `df2cf83190d7e53d0b8a3855872ddd12ec47df06`، مصدر ZIP2 المثبت في workflow: `15964ea8f246b6e076ce26b60931ee2e1a9a2385`. جميع هويات الأصول الأصلية التفصيلية تبقى في runner المؤقت، لا تنشر في السجل العام.
- [46633059287 / job142592335805](https://github.com/alwansan/raf/actions/runs/46633059287/job/142592335805)، head `343db9fa339236508158edc29d3e21f78918d3bb`، [receipt](../GT/sessions/20261129-top-material-engine-context/actual-46633059287.json): مشهد أصلي مُصدَّر، source mesh/LOD1، PNG Material محفوظ، شيدر Dummy A وشيدر مقبول B بنفس GUID، ضابط clear وتكرار وعودة A. 22+28 أبيض، 19+17 chromatic في نفس المواضع، 50/50 changed، 0 magenta-like، exact disk/pixel rollback. عودة اللون داخل Unity التشخيصي فقط؛ لا Android Player أو runtime route proof. لا أدعي تحديد اسم مجسم مرئي من اللعبة لأن الإثبات العلني مجمع.
- [46637860037 / job142609008392](https://github.com/alwansan/raf/actions/runs/46637860037/job/142609008392): 42/42 native texture transfer و14/14 selected materials، 254 renderer slots (121 scene/133 prefab)، rollback exact. [46642774465](https://github.com/alwansan/raf/actions/runs/46642774465): قبول خاص 42/42 لا يغلق B46 العام. [46650896033](https://github.com/alwansan/raf/actions/runs/46650896033): 287 GUID/563 slots/172 Material files خارج المختارات، متطابقة A/B/A. لا تُحسب 254 خانة كعدد مجسمات مُصلَحة.
- [46669567547 / job142720755518](https://github.com/alwansan/raf/actions/runs/46669567547/job/142720755518)، head `e38ef423a63d29af269f714d9ef1cdf8e88fc70c`، [receipt](../GT/sessions/20261129-top-material-engine-context/actual-46669567547.json): 283 Texture2D/559 slots و4 other textures/4 slots، 0 eligible، 0 authenticated، لا تصنيف أسباب الرفض الحقيقي. full B46 REJECTED missing_texture_guid.

## القرار التنفيذي
إعادة نفس نطاق المصدر مرة واحدة لأن المخرجات الأصلية أزيلت. لا إعادة draw أو texture GPU. نستخدم observer محفوظاً من GT blob `cda0cc76bcaa3e156a36fe86470170543d56fac5`، audit القديم `e5123e3b215498fa7acd07b5d87445bafdd15620`، audit المؤقت المتوقع `9c07905e3de6b8bbbe12fb72a09ee13c569166df`. اختبارات GT السابقة 8 و6 (مؤلفة) تُعاد كحارس دخول لا كدليل جديد. workflow وحده يطبق الرقعة اختيارياً في runner؛ أصل audit في المستودع لا يتغير. نفس قيود 32MiB payload و256MiB provider، نفس source staging وno LFS، same-instance W1/B02، read-only token، safe aggregate counts فقط، cleanup always. حارس مستقل يتحقق من مجموع 12 فئة+eligible=283، التاريخ 287/563/172، وأنه لا تثبيت أو إصلاح أو تخفيف gate. لا يُرسل أي asset أو trace أو اسم/معرّف أصل ضمن artifact. لا إعادة توجيه لفرع GT.

## عدادات الدفعة
| المقياس | الحالة |
|---|---|
| الحالات المطابقة المصدرية | 283 Texture2D + 4 أنواع أخرى خارج الدفعة المختارة |
| المرشحون المؤهلون تاريخياً | 0/283 |
| الإصلاح المثبت داخل اللعبة | 0 |
| المتبقي | 287 هدفاً مفقوداً في B46 العام؛ حجم مجموعة البياض الفعلية داخل اللعبة غير محسوم |
| نتيجة العمل المستقل | PREPARED_PENDING_ACTUAL |

المطلوب بعد التشغيل: سجل head/run/job/artifact والنتائج الفعلية؛ اختر مجموعة واحدة مشتركة السبب قابلة للإصلاح دون تجاوز guards. لا تبنِ XAPK. لا توصية بإصدار حتى دمج GT وإغلاق G0–G6 بأدلة تشغيل اللعبة.
