# RAFT Android — العامل الخامس: إثبات داخل اللعبة
2026-12-08 | المسار المستقل | الحالة: OPEN، لا إصلاح داخل اللعبة مثبت.

## التكليف
إثبات إصلاح مجسم أبيض واحد داخل مشهد اللعبة الفعلي على Android (وليس إعادة تركيب/مشهد مصغر)، بنفس المشهد والكاميرا والإضاءة والرسم A/B/Arollback. تمييز shader/pass/program/specialization الفعلي عن material identity/texture bindings وعن قيم الإضاءة الفعلية. إثبات white→chromatic مع ثبات التغطية وضابط غير متأثر وعدم اختفاء أو magenta، وتكرار وrollback مطابقان. لا تُغيّر الإضاءة أو الخامات مع الشيدر في ذراع واحد؛ التدخل الواحد محدد وموثق. لا قبول دون تحقق runtime فعلي.

## أساس ثابت
- فرع الكتابة الوحيد: `experiment/raft-in-game-proof` في alwansan/raf.
- base SHA `9a88bbe4a89dd127973917256b585b954c40e7f6` (أحدث HEAD المرصود لـWHITE_MESH، يحتوي المسار Vulkan ومحقق specialization وإصلاح تجهيز الأدوات، لا دمج).
- [WM handoff pinned](https://github.com/alwansan/raf/blob/9a88bbe4a89dd127973917256b585b954c40e7f6/clients/WHITE_MESH/HANDOFF_WM01_DIRECT_AR.md).
- [GT pinned](https://github.com/alwansan/raf/blob/1769dac1267f0b1736e4a5fba7d2dcaf7abf120b/clients/GT/RESTORE_AR.md) وstate.json على SHA نفسه، قراءة فقط. GT لا يغلق G0–G6 ولا يثبت تشغيل اللعبة الكاملة. اختير WM كأساس لأدوات تجربة الشيدر المثبتة؛ نستفيد من أدلة GT دون دمج أو تعديل فرعه.
- [48088059007/job147553893931](https://github.com/alwansan/raf/actions/runs/48088059007) head 6cf66af277c71b6f3c42e5dc730de67790f73514: case0 فقط، 96 physical frames، 48 layer pairs، A/rollback تخصص مطابق، B مسار تشخيصي فريد؛ A engine redirect في مشهد مصغّر وليس PC shader أو اللعبة.
- [48020123174](https://github.com/alwansan/raf/actions/runs/48020123174): reduced-scene shader-only ABA 471 conservative white→chromatic points. [48058878769](https://github.com/alwansan/raf/actions/runs/48058878769) B فقط، source trilight بدل flat، 600/600؛ لا خلط بعامل الشيدر أو تعميم على اللعبة.
- [48105126330/job147614672262](https://github.com/alwansan/raf/actions/runs/48105126330) head 9ea3c46063ef9c016d2446df2c8b4988d4b497ca، عند الفحص in_progress، لا artifact بعد. source-free Vulkan player وobserver NDK build وrecovery 7 passes/40 diagnostic additions نجحت، مرحلة build private 564 candidate جارية؛ لا نتائج الحالتين 1/2 بعد. لا rerun أو dispatch على WM، ولا نسخ تشغيل مكرر. الفشل السابق 48098495940 exit124 في إعداد الأدوات، عولج في التشغيل الجاري.
- Actions الخاصة بهذا الفرع: لا تشغيل إثبات بعد.

## قيود
لا كتابة على GT/WHITE_MESH/labs ولا merge ولا استدعاء ولا تغيير الجداول. لا رفع source/أصول مشتقة خاصة/أسرار أو صور/حزم غير مأذون بها. أي أصل أصلي يبقى في بيئة CI الخاصة وبالوصول المشروع المصرح فقط؛ لا تجاوز ضوابط الوصول أو النقل. لا هاتف أو ARM64 أصلي شرطاً للبدء (x86_64 Vulkan Android أولاً)، لا APK إلا بعد إثبات داخل اللعبة ومع حق توزيعه، لا XAPK قبل الدمج المأذون وG0–G6 وحقوق الأصول. عند عائق بناء: اختبار أصغر لأول بوابة فاشلة، لا إعادة بناء طويلة بلا تغيير. لا وصف READY قبل الدليل.

## نقطة الاستئناف التالية
1. افحص أحدث تشغيل WM المذكور وأي لاحق متاح من HEAD/receipt وJobs/Artifacts دون تعديل؛ سجل النتيجة الفعلية فقط.
2. جرد مدخلات البناء الفعلي المأذونة وسلسلة المصدر وملفات تشغيل اللعبة والمشاهد (لا تسحب أو تنشر أصولاً). أول بوابة: هل توجد طريقة حالية مثبتة للحصول على Player Android قابل لتشغيل مشهد أصلي كامل، لا bundle مصغر؟ تحقق من مراجع GT/WM وأدوات البناء والأدلة. لا تساوِ وجود أصول/ملفات export مع مشهد قابل للتحميل.
3. حدد هدفاً واحداً بهوية المصدر وRenderer/mesh/material/scene موثقة من نفس export؛ اختره بناء على دليل فعلي لا بالاسم. قبل الشيدر: لقطة A للبياض داخل المشهد الحقيقي مع كاميرا/إضاءة/وقت/حالة scene ومراجع runtime ثابتة. ثم تغيير واحد B وrollback A' في نفس البيئة. قياس coverage/white/chroma/neutral/black/magenta/occlusion وضابط غير متأثر؛ سجل pass/keywords/VS-FS/spec ومراجع texture والـlight/probe/SH الفعلية؛ لا تدّعِ full pipeline identity من raw pair.
4. أولاً مصدر-حر لاختبار عقد الإثبات وأي بوابة مفقودة، لا تعيد الأدلة المصغّرة. إن لم تتوفر مدخلات أصلية مصرح بها أو لا توجد وسيلة بناء/تشغيل كاملة، سجل العائق الدقيق وأصغر اختبار مفيد. لا تسمي المشهد المصغر لعبة.
5. بعد نجاح مثبت داخل اللعبة فقط: APK تشخيصي إن كان التوزيع مأذوناً، اختباره، رابط artifact/SHA256/commit/run/scene وخطوات قصيرة. لا جاهزية الآن.
