# استئناف GT — RAFT | 8 ديسمبر 2026 (بغداد)

**الفرع الوحيد للكتابة:** `feature/android-native-port`. اقرأ [قرار المالك](OWNER_DIRECTIVE_RESTORE_FIRST_AR.md) و[الخطة الحية](RESTORATION_PLAN_AR.md) و[الخطة الآلية](RESTORATION_PLAN.json) و[state.json](state.json) و[الذاكرة](MEMORY.md) و[دليل سجل الأدلة](ledger/README.md). المفتاح الحي المشترك: `latest_sh_paired_member_load_actual_checkpoint`؛ اقترن بأحدث HEAD ونتيجة Actions ولا تعتمد على تاريخ رأس هذه الصفحة وحده. [مرجع علي المثبت 1a78eb276](https://github.com/alwansan/raf/blob/1a78eb2764d39550f59e2948ae5ed89033c8ab73/clients/GT/RESTORE_AR.md).

## تعليمات الاستئناف

مسؤولية GT شاملة لكل موارد RAFT الأصلية في ZIP2: المشاهد، المجسمات، الخامات، التكستشرات وMip/Arrays، الألوان والشيدرات وكل variants/passes، الماء وFFT/Foam/Depth، السماء والإضاءة والظلال والجسيمات والنار وPostFX والواجهات. حافظ على G0–G6، أولوية الإصلاح الحقيقي، تأجيل الأنيميشن، والعمل في الفرع المأذون فقط. لا تستبدل أصلًا بـDummy، لا تدّعِ إثبات اللعبة من Unity المعزول، لا تبنِ XAPK قبل استيفاء الاستعادة. لا تكرر تشغيلًا قائمًا أو دليلًا مكتملًا. اقرأ فروع الفريق للقراءة فقط، ولا تنتظرها إن وجدت عملًا مستقلًا منتجًا.

## آخر أدلة GT المثبتة

- [48142865245](https://github.com/alwansan/raf/actions/runs/48142865245) نجاح Unity Vulkan المعزول المشتق من الأصل بعد إصلاح وسم صورة Docker؛ head `f53e7b5a183a4ed18927335e87ae5d5ce84782bb`. [الإيصال](sessions/20261208-sh-live-template-capture-prefix-actual-48142865245.json): 18 مرحلة ملتقطة و14 تصادم إحداثيات، 2,589 استدعاء/عودة؛ KHR create 1,355 / update 57 / destroy 1,177، لا downstream مفقود. 152 عدادًا في إعادة قراءة نفس التشغيل؛ 131 متساوية تاريخيًا و21 مختلفة، لا ادعاء تطابق تاريخي كامل أو ربط دلالي لكل draw.
- [48147180732](https://github.com/alwansan/raf/actions/runs/48147180732) نجاح معايرة Vulkan مؤلفة، head `368bdd68bdd98b03882e364cd0795adf7d20f7d4`. [الإيصال](sessions/20261208-sh-template-metadata-canary-actual-48147180732.json): 13+14 ضابطًا، 7 أجيال قالب/14 مدخلًا/21 عنصرًا، 4 تحديثات و3 template push و2 direct push. إعادة 6,144 قيمة لون مطابقة من [48141038437](sessions/20261208-sh-template-pixel-canary-actual-48141038437.json)، لا قراءة pData أو إثبات اللعبة.
- [48149177579/job147771318049](https://github.com/alwansan/raf/actions/runs/48149177579/job/147771318049) **PASS**، head `ee9b61ee1301d2510fe1f00be70f20a41334a8db`، artifact `16208864258`، [الإيصال الفعلي](sessions/20261208-sh-live-template-generation-prefix-actual-48149177579.json). 13 ضابطًا و6,144 قيمة معايرة مطابقة على الطبقة النهائية، 39 عدادًا في الالتقاط الأصلي المعزول: 1,351 قالبًا مؤهلًا، 7,789 مدخلًا منها 3,537 dynamic UBO و4,252 other؛ 57/57 تحديثًا من جيل التخطيط نفسه، 1,173 حذفًا معلومًا و178 قالبًا حيًا، صفر أخطاء مراقب. التحقق المستقل والتنظيف PASS. اختلاف 4 create/destroy عن التشغيل السابق لا يعني إخفاقًا أو تطابقًا تاريخيًا.
- **PASS** [48158849067/job147805561725](https://github.com/alwansan/raf/actions/runs/48158849067/job/147805561725)، head `47ddd55b3138478faa031339bec5cd5d593925b3`، [إيصال مصنف أنواع الواصفات ومواضع dynamic offsets](sessions/20261208-sh-descriptor-slot-model-actual-48158849067.json). نجحت 32/32 ضابطًا مؤلفًا في CI، 11 نوعًا أساسيًا وفئة unknown، حدود binding، ترتيب set/binding/array، firstSet غير صفري، وعدم الخلط بين تحديث جزئي وعدد المواضع؛ guard 48158848787 PASS. هذا نموذج JS مؤلف وليس اختبار native أو أصل. الخطوة التالية معايرة Vulkan native مؤلفة مستقلة لنفس التصنيفات قبل توسيع الأصل. لا قراءة pData أو ذاكرة الأصل، لا ربط لكل draw أو اكتمال API، G0–G6 مفتوحة، لا إنتاج أو جهاز أو XAPK.

- **PREPARED / تشغيل جارٍ** [48160764198](https://github.com/alwansan/raf/actions/runs/48160764198)، head `6d03159447878be7b6473407c4955f20c2792280`، [إيصال المعايرة native](sessions/20261208-sh-descriptor-slot-native-prepared.json). قوالب CPU Vulkan حقيقية للأنواع الأساسية الـ11، 12 مدخلًا و4 عمليات bind و18 موضعًا ديناميكيًا مخططًا؛ مقارنة baseline/observed والموديل السابق والعدادات الـ39، بلا draw أو submit أو قراءة payload أو أصل. افحص النتيجة النهائية والتنظيف؛ لا تكرر التشغيل أثناء عمله.

## مسارات الفريق — للقراءة فقط

- IN_GAME_PROOF [48145563489](https://github.com/alwansan/raf/actions/runs/48145563489): 17 مرحلة ناجحة، تجهيز المتطلبات الفعلية جارٍ عند الرصد، لا دليل APK أو مشهد لعبة مثبت بعد.
- WHITE_MESH [48146754640](https://github.com/alwansan/raf/actions/runs/48146754640): فشل التحقق المستقل لكل حزمة من 9 حزم؛ لا قبول كامل جديد ولا دمج تلقائي. راجع [استعادة العامل](https://github.com/alwansan/raf/blob/experiment/white-mesh-batch/clients/WHITE_MESH/RESTORE_AR.md).
- لا تغييرات على فروع الفريق. G0–G6 مفتوحة. تحقق من بقية G0–G6 عبر الخطة والسجل قبل كل دفعة، ولا تحصر المسؤولية في هذا المسار.

## السجل التاريخي دون حذف

نُقلت النسخة الطويلة السابقة حرفيًا دون أي تغيير في blob إلى [سجل الاستعادة حتى 8 ديسمبر](RESTORE_HISTORY_20261208_AR.md)، blob `2cfbb77d78abf8b2f8fdd8164ada09155ab2056e`، والنسخة المثبتة في [الرأس السابق](https://github.com/alwansan/raf/blob/8011e208acc01c5eb264a946f94fa5be5b7cb884/clients/GT/RESTORE_AR.md). [سجل 28 نوفمبر](RESTORE_HISTORY_20261128.md) محفوظ أيضًا. تبقى جميع الإيصالات والخطط والذاكرة وروابط السجل في أماكنها. لا يعتبر اختصار مدخل الاستعادة اختصارًا لنطاق المسؤولية.
