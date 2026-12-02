# RAFT — خلاصة الأدلة وحدود مختبر Android

تاريخ التحقق: 29 نوفمبر 2026. الفرع الوحيد: `qa/android-emulator`. رأس الكود الذي اختُبر: `d78ca8dcc6e98b782fd619dda23bfe2124a47b4a`. هذه خلاصة مستقلة، وليست قرار إغلاق بوابات الفرع العامل. جميع اختبارات الرسوم الجديدة اصطناعية، وليس فيها شيدر أو أصل للعبة. اختبارات الإصدار التاريخي تستعمل APK وOBB مطابقين للإصدار المثبت فقط؛ لا بناء XAPK جديد.

## توجيه دائم من مالك المشروع لجميع عملاء RAFT — 2 ديسمبر 2026

- يستمر المختبر في الاختبارات الممكنة على محاكي x86_64 المتاح (Android API 35)، بما فيها مسارات ARM64 المترجمة عبر Native Bridge عندما تكون مفيدة؛ لا يُبحث عن محاكي أو runner ARM64 أصلي، ولا يُعاد اختبار ARM64 الأصلي ضمن العمل المعتاد.
- اختبار النتيجة النهائية على ARM64 الحقيقي مسؤولية علي بعد انتهاء جميع العملاء من العمل. حالته **مؤجل لاختبار المالك على الجهاز الحقيقي**؛ لا يعتبر ناجحاً ولا عائقاً يمنع استمرار عمل المختبر أو الفرع الرئيسي. لا تُقدَّم الترجمة الثنائية أو SwiftShader دليلاً على توافق الهاتف.
- على جميع عملاء RAFT (GT والفرع الرئيسي ومختبر المحاكي ومختبر المرئيات وأي عميل يستأنف العمل) مراعاة هذا القرار عند التخطيط والتسليم. يكفي استعمال نتائج المختبر كدليل اختياري ضمن حدودها؛ لا يُطلب من علي اختبار وسيط على ARM64 لمجرد غياب البيئة، ولا يُبنى XAPK من هذا المختبر.
- تبقى أدلة الفشل السابقة لـARM64 الأصلي محفوظة تاريخياً؛ لا يُعاد تصنيفها نجاحاً. لا تغيير لبوابات الصحة الرسومية أو دخول العالم أو شروط الاختبارات المتاحة. هذا القرار يعلو على الخطط التاريخية أدناه التي تقترح البحث عن ARM64 أصلي.

## 1. إمكانات البيئة

Android API 35، مضيف وضيف x86_64، Vulkan SwiftShader Device (Subzero) API 1.3.0 (تنفيذ برمجي، لا GPU الهاتف). مسار JNI ARM64 داخل الحزمة مترجم عبر libndk_translation.so، وليس ضيف ARM64 أصلياً.

[Smoke 46236792360](https://github.com/alwansan/raf/actions/runs/46236792360) كرر سبعة نجاحات مستقلة (GLES/إدخال/لقطات، Vulkan transfer، فيديو، ARM64 JNI، ARM64 Vulkan، ARM64 shader، split). [الوظيفة الثامنة](https://github.com/alwansan/raf/actions/runs/46236792360/job/141264493229) فشلت قبل الإقلاع: Android SDK unavailable for aarch64، و/dev/kvm غير موجود. لا تعتبر run الإجمالي نجاحاً.

## 2. سلسلة الرسوم الاصطناعية المثبتة

| المرحلة | التنفيذ | دليل Actions |
|---|---|---|
| Compute بصور RGBA32F/RGBA16F | 2/2 مسارين، 16+16 بكسلاً صحيحاً، sentinel يرفض واحداً | [46236792404](https://github.com/alwansan/raf/actions/runs/46236792404) |
| مرجع DFT/FFT مستقل CPU | 16 وسيطة، 16 نهائية، 16 مسترجعة، 7 ضوابط | [46230876136](https://github.com/alwansan/raf/actions/runs/46230876136/job/141246150811) |
| FFT 4×4 على RG32F/RG16F | 2/2 مسارين، تطابق المرجع المثبت | [46236792356](https://github.com/alwansan/raf/actions/runs/46236792356) |
| قراءة FFT بالفلترة الخطية | 2/2 مسارين، 16 طبيعية و16 ضابطاً، انتشار sentinel إلى 4 | [46233872257](https://github.com/alwansan/raf/actions/runs/46233872257) |
| Fragment Shader إلى RGBA32F | 2/2 مسارين، 16 صحيحة، رفض غياب الرسم في 16 | [46236792365](https://github.com/alwansan/raf/actions/runs/46236792365) |
| مزج straight alpha 0/0.25/0.5/1 | 2/2 مسارين، لكل صيغة 16 صحيحة، تعطيل المزج يختلف في 12، غياب الرسم يختلف في 12 | [46236792463](https://github.com/alwansan/raf/actions/runs/46236792463) |

آخر دليل كامل: [x86_64/job 141264493603](https://github.com/alwansan/raf/actions/runs/46236792463/job/141264493603) و[ARM64 translated/job 141264493364](https://github.com/alwansan/raf/actions/runs/46236792463/job/141264493364). كل صيغة في كل وظيفة: COMPUTE_READBACK first_bad=0 second_bad=0 sentinel_bad=0 control_positive_mismatches=1؛ FFT_BLEND_DISABLED_CONTROL unblended_bad=0 rejected_as_blended=12؛ FFT_RASTER_READBACK normal_bad=0 control_bad=0 propagated=4 no_draw_bad=0 no_draw_rejected=12.

SHA256 للمرجع العددي المثبت: `a3ee962c94d68f1ffae375f70b188786e2e5e5986df849e701d5d4eb777721f8`.

النتيجة: ثبت مسار Vulkan الحسابي والرسم والمزج المصطنع من نفس الصورة في البيئة المذكورة. لا يثبت ذلك أي مسار استيراد Unity أو بايتات شيدرات RAFT أو صحة ماء/نار/رغوة/ظلال أو أداء هاتف.

## 3. الإصدار التاريخي الحقيقي build 112

مرجع الإصدار: `android-early-test-44053092399-1` عند `f5115a4eb3593e91228d2f05727604ab69b1eaf6`، package=`com.alwansan.raft.androidtest`، versionCode=112. ليس أحدث build ولا build 89.

| البوابة | الحالة الدقيقة | الدليل |
|---|---|---|
| APK | بصمة وتوقيع وهوية ABI ومكتبات Unity/IL2CPP مثبتة | [46200344493](https://github.com/alwansan/raf/actions/runs/46200344493/job/141150887260) |
| OBB المضيف | أجزاء ثلاثة وإعادة تجميع وبصمة مثبتة | [46203550624](https://github.com/alwansan/raf/actions/runs/46203550624/job/141160940984) |
| التثبيت وقراءة OBB في الضيف | APK مثبت ABI arm64-v8a مترجم؛ shell يقرأ الملف المطابق كاملاً | [46205187535](https://github.com/alwansan/raf/actions/runs/46205187535/job/141166130998) |
| بدء Unity وقراءة OBB من التطبيق | logger.ready، قراءة أول بايت لعينة من Unity ZIP، scene.loaded | [46206768568](https://github.com/alwansan/raf/actions/runs/46206768568/job/141171140942) |
| العرض | MainMenuScene، OpenGLES3، 3/3 لقطات foreground غير متجانسة، ليست مقارنة مرجعية للرسوم | [46212940024](https://github.com/alwansan/raf/actions/runs/46212940024/job/141190484505) |
| HOME ثم العودة | pause/focus وعكسهما، نفس PID/session، 3 نوافذ إطارات بعد العودة | [46216076164](https://github.com/alwansan/raf/actions/runs/46216076164/job/141200399955) |
| اكتشاف New World | تسمية بصرية ثابتة في لقطتين، OCR مقيد، لا يثبت معالج الزر | [46217641190](https://github.com/alwansan/raf/actions/runs/46217641190/job/141205225376) |
| فتح نموذج العالم | غير مثبت بعد النقرة، اللمس المستمر، والفأرة | [tap](https://github.com/alwansan/raf/actions/runs/46219235385/job/141210052076)، [hold](https://github.com/alwansan/raf/actions/runs/46223561562/job/141223441904)، [mouse](https://github.com/alwansan/raf/actions/runs/46226547270/job/141232785694) |

بصمة APK: `bcd1afd47ec5b482edb57c425639225bf3abc8afcda3b06d2b19178eb706e7a8`، 675178937 بايت.
بصمة OBB: `62fe4d5d136911a0b5f96780df41929d1bb727d32406a2c10c95ce364bdd450a`، 2328611160 بايت.

ملاحظات: FPS الخاص بالقائمة منخفض جداً في المحاكي البرمجي (مثلاً 0.05–1.14 في اختبار الفأرة قبل الحدث)، ولا يمثل أداء الهاتف. main_obb_guid_warning_count=0 وoptional_patch_guid_warning_count=2 في بدء التشغيل الموثق؛ ليست هذه دليلاً على تحميل موارد المحرك كاملة. اختبار قراءة عينة OBB ليس إثبات فتح موارد المحرك الفعلية. إرسال حدث Android ونجاح المستقبل الاصطناعي للفأرة ليسا إثبات وصول الحدث إلى معالج Unity للزر.

## 4. ما بقي مفتوحاً ومتى نتابع

- **العالم والحفظ واللعب:** لم يثبت إنشاء العالم أو دخوله. لا ادعاء بحفظ/تحميل أو حركة أو تزامن. لا تكرر الاختبارات الثلاثة نفسها بلا دليل جديد. يمكن استئناف هذا المسار عند توفر دليل مستقل من تجربة المستخدم أو تشخيص مصدر مسار الإدخال يحدد فرضية قابلة للفصل.
- **ARM64 الأصلي:** مؤجل لاختبار علي على الجهاز الحقيقي بعد انتهاء العمل؛ لا بحث عن runner بديل أو إعادة تشغيل لهذا المسار، ولا اعتبار الترجمة الثنائية إثباتاً له.
- **المياه والنار والمجسمات:** تحتاج أدلة source-bound من الفرع العامل أو نسخة يوافق المستخدم على اختبارها، ثم تجربة جهاز. لا يُبنى XAPK في المختبر ولا تُغلق مراحل G0–G6 استناداً إلى الاختبارات الاصطناعية.
- **التجارب التالية:** إذا ظهر عائق تقني محدد في الفرع العامل، أضف اختباراً اصطناعياً مستقلاً يعزله ويحدد ضابط رفض قبل التنفيذ. لا تستنزف CI بتوسعة عامة بلا سؤال هندسي جديد. يمكن استعمال دليل المختبر الحالي كمرجع اختياري دون تعديل الفرع العامل أو إيقافه.

هذه الخلاصة لا تحتوي ملفات اللعبة أو صورها أو OCR خاماً؛ الروابط إلى سجلات النتائج الرقمية. لا تعتبر تاريخ README نفسه إصداراً جديداً أو إعادة تحقق لجميع بوابات اللعبة.


## تحديث تشغيل التوثيق

[46238346297](https://github.com/alwansan/raf/actions/runs/46238346297) على رأس التوثيق `78734c95c0c6904cbafff406419c5405bf9f7a8d` كرر 7 نجاحات x86_64 وفشل ARM64 الأصلي قبل الإقلاع (SDK وKVM غير متاحين). لتجنب استنزاف CI استُثني الدفع الذي يغيّر Markdown فقط من smoke؛ لم يتغير نطاق اختبارات الكود أو وضع ARM64 أو مسارات التحقق الأخرى.


## اختبارات x86_64 بعد قرار 2 ديسمبر

- [Smoke 46806423462](https://github.com/alwansan/raf/actions/runs/46806423462) و[46807362475](https://github.com/alwansan/raf/actions/runs/46807362475) نجحا 7/7 دون ARM64 أصلي. [Mip 46807362529/job 143208638562](https://github.com/alwansan/raf/actions/runs/46807362529/job/143208638562) نجح فعلياً: GLES3 SwiftShader، RGB8/RGBA8 بأبعاد 7×5 و3×2 و1×1، 42 بكسلاً مطابقة، 3 ضوابط رفض 6/6 لكل منها، استعادة 6/6. لا يدعي توافق هاتف أو أصل لعبة. تفاصيل البصمات في README.
- تجربة UV للمجسم المفهرس: 16 بكسلاً، offset/normalization/index count وضوابط رفض 16/15/8؛ التنفيذ الفعلي معلق. اختبار مستقل لبيانات مؤلفة، لا يدعي إصلاح المجسمات البيضاء.


## تحقق UV ومرحلة Alpha

- [Mesh UV 46807951916/job 143210605401](https://github.com/alwansan/raf/actions/runs/46807951916/job/143210605401) SUCCESS: GLES3، 16/16 normal/restored، ضوابط offset=16، normalization=15، index count=8 مخالفة للناتج الصحيح، كل نتيجة ضابط تطابق المرجع. بيانات اصطناعية فقط.
- اختبار GLES3 array/mip/alpha الجديد: طبقتان ومستويان، ست حالات × أربعة بكسلات، مرجع CPU مؤلف ناجح؛ GPU معلق. لا ادعاء لإصلاح Fire34 أو الهاتف. تفاصيل في README.


## تحقق Alpha وتجربة ضغط التكستشرات

- [Alpha 46809177140/job 143214755696](https://github.com/alwansan/raf/actions/runs/46809177140/job/143214755696) SUCCESS: ست حالات × أربعة بكسلات تطابق مرجعها؛ الأسود غير المرغوب ظهر في ضوابط wrong layer وblend off وforced opaque فقط. لا Fire34 حقيقي. Smoke 46807951815 نجح 7/7.
- تجربة DXT1/DXT5 مؤلفة بأبعاد فردية ومقارنة RGBA8 إلزامية، مع فصل إعلان دعم الضغط عن التنفيذ الفعلي؛ CI معلق. تفاصيل في README.


## DXT: فصل دعم الضغط عن مسار RGBA8

- [46810400920/job 143218865223](https://github.com/alwansan/raf/actions/runs/46810400920/job/143218865223) SUCCESS بوابة التشخيص فقط: RGBA8 المرجعي 2/2 (42 بكسلاً لكل صيغة)، DXT1/DXT5 compressed_passed=0 unsupported=2 على GLES3 SwiftShader. لا فك أو رفع مضغوط فعلي في ذلك الاختبار. Smoke 46809177042 نجح 7/7.
- تجربة CPU decode مؤلفة داخل Android ثم رفع الناتج نفسه إلى GLES3؛ 12 عمليات رفع و36 رفض طول مخططاً، ضابطا BC1/BC3 إضافيان. التنفيذ معلق؛ لا أصل لعبة أو إصلاح إنتاجي. تفاصيل README.


## BC decode ومرحلة AG normal

- [46811545570/job 143222736214](https://github.com/alwansan/raf/actions/runs/46811545570/job/143222736214) SUCCESS: فك BC1/BC3 المؤلف داخل Android CPU، 12 رفع RGBA8،36 رفض طول،32 بكسل literal،42/42 لكل صيغة GPU؛ compressed native=0. Smoke 46810400918 و46811545458 نجحا 7/7.
- AG normal مؤلف من BC3 ثم RGBA8 مع light readback، 3 ضوابط لكل منها 16 مخالفة للمرجع الطبيعي. الحساب تحقق، التنفيذ الفعلي معلق. لا دليل على إصلاح DXT5nm الأصلي أو G6. تفاصيل README.


## AG normal ومرحلة histogram

- [46812805721/job 143226992937](https://github.com/alwansan/raf/actions/runs/46812805721/job/143226992937) SUCCESS: 16 decode، 5×16 GPU max_error=0، 3 ضوابط normal/light ترفض16/16 لكل منها. Smoke 46812805642 7/7. ليس DXT5nm أو إضاءة RAFT الأصلية.
- تجربة Vulkan histogram مؤلفة (64 bins،16×16 groups،19×17 مدخل، خمسة حالات) لدعم PostFX اختيارياً؛ الحساب مستقل ناجح، التنفيذ معلق. لا شيدر Unity أو تغيير الفرع العامل. تفاصيل README.


## Histogram ومرحلة Depth/Shadow

- [46813997707/job 143230934739](https://github.com/alwansan/raf/actions/runs/46813997707/job/143230934739) SUCCESS: Vulkan1.3 SwiftShader، 5×64 bins صحيحة، sums323/515/272/323/323، الضوابط رفض64/31/45، guards=0 errors. Smoke 46813997724 7/7. لا أصل لعبة.
- تجربة depth-only FBO وsampler2DShadow مؤلفة: 7×16 بكسلاً raw و7×16 shadow؛ فصل ترتيب الرسم الصحيح، overwrite/missing/clear وcompare الخاطئ. المرجع الحسابي ناجح، التنفيذ معلق. لا إثبات ظلال RAFT الأصلية. تفاصيل README.


## Depth/Shadow ومرحلة Depth Copy

- [46815135654/job 143234773255](https://github.com/alwansan/raf/actions/runs/46815135654/job/143234773255) SUCCESS: 7×16 raw و7×16 shadow مطابقان، max_raw_error=0؛ ضوابط ترتيب/overwrite/missing/clear/compare ثبتت. Smoke46815135570 كان6/7 والفيديو جارياً.
- اختبار Depth Copy مؤلف: نسخ depth blit بين أهداف مستقلة واختبار تغير المصدر/نسخ جزئي ومصدر خاطئ/استعادة؛9×16 بكسلاً، مرجع الحساب ناجح، التنفيذ معلق. ليس شيدر Unity الأصلي. تفاصيل README.


## Depth Copy ومرحلة Cubemap

- [46816513674/job 143239373958](https://github.com/alwansan/raf/actions/runs/46816513674/job/143239373958) SUCCESS: ثلاث تكستشرات عمق منفصلة،9×16 raw pixel checks، max_error=0، استقلال الوجهة بعد تغيير المصدر. Smoke46815135570 و46816513647 نجحا7/7. لا تنفيذ شيدر RAFT الأصلي.
- Cubemap مؤلف 6 أوجه ×3 Mip و54 عينة صحيحة مخططة، ضوابط swap/mirror/mip=8/24/24، استعادة24. الحساب تحقق، التنفيذ الفعلي معلق. لا أصل السماء أو اختبار الهاتف. تفاصيل README.


## Cubemap ومرحلة Light hierarchy/UBO

- [46817580526/job 143242978383](https://github.com/alwansan/raf/actions/runs/46817580526/job/143242978383) SUCCESS: 18 رفعاً،54/54 عينات صحيحة، swap/mirror/mip=8/24/24، restored24. Smoke46817580447 7/7. لا Skybox أصلي.
- تجربة light hierarchy/UBO مؤلفة: 144B std140 و6 offsets، parent local-to-world، أعلام التمكين، range/type؛9×16، سبع حالات اختلاف مخططة16/16. CPU تحقق، GPU معلق. لا إضاءة RAFT الأصلية. تفاصيل README.


## Light hierarchy/UBO ومرحلة Pass state

- [46818828941/job 143247130298](https://github.com/alwansan/raf/actions/runs/46818828941/job/143247130298) SUCCESS: ستة offsets std140 و9×16 readbacks max_error=0؛ 7 حالات اختلاف16/16. Smoke46818828750 7/7. لا إثبات إضاءة RAFT الأصلية.
- تجربة authored stencil/ColorMask مع نفس linked program في مرحلتين،7×16 لكل مرحلة؛ ضوابط المرجع16/8/8/8/8 في consumer وwriter leak8؛ مرجع CPU ناجح، التنفيذ معلق. لا إثبات TMP/Unity أو الهاتف. تفاصيل README.


## Pass state ومرحلة Material color space

- [46820040532/job 143251201693](https://github.com/alwansan/raf/actions/runs/46820040532/job/143251201693) SUCCESS: 112 writer +112 consumer checks، شيدر واحد، ضوابط stencil/color masks تطابق المرجع. Smoke46820038536 كان6/7 والفيديو جارياً. لا TMP أصلي.
- Material color space مؤلف: sRGB albedo/linear data وtint، target linear، 7×16 checks؛ ضوابط تغيير format/sampler/white/tint، الحساب تحقق والتنفيذ معلق. لا أصل اللعبة ولا إصلاح المجسمات البيضاء. تفاصيل README.


## Material color ومرحلة Vulkan BC

- [46821555109/job 143256254929](https://github.com/alwansan/raf/actions/runs/46821555109/job/143256254929) SUCCESS: 5 uploads،7×16 checks، max_error≤1، خمسة ضوابط16/16. Smoke46820038536 7/7،46821554863 6/7 والفيديو جارياً. ليس أصل الخامات.
- Vulkan BC1/BC3 admission مؤلف: RGBA8 إلزامي، ضغط مباشر مشروط بالقدرات،3×16 لكل مسار و4 guards؛ التنفيذ معلق. لا دليل دعم مباشر أو أصل اللعبة. تفاصيل README.


## Vulkan BC: FAIL وتشخيص جديد

- [46822798322/job143260410826](https://github.com/alwansan/raf/actions/runs/46822798322/job/143260410826) FAIL: textureCompressionBC=1 وكل formats admitted، RGBA8 96/96، BC1 alpha direct normal 12 mismatched/16، BC3 غير منفذ. Smoke46822798352 و46821554863 PASS7/7. لا علة مثبتة ولا direct compressed PASS.
- أضيف BC1 opaque ومقارنة textureLod/texelFetch، قيم mismatch لكل بكسل ومواصلة BC3 بعد mismatch مع إبقاء الفشل النهائي. CPU literal48/48، GPU معلق. تفاصيل README.


## Vulkan BC: كل العينات صفرية وتشخيص النقل

- [46823929949/job143264199305](https://github.com/alwansan/raf/actions/runs/46823929949/job/143264199305) FAIL: RGBA8 192/192، admitted BC1/BC3 جميع 192 قراءة صفرية (176 مخالفة و16 شفافة صحيحة)، كل guards سليمة. Smoke46823929963 7/7. لا علة جذرية مثبتة.
- تشخيص split submission وraw roundtrip مستقل، يقرأ البايتات الفعلية والـguards ثم pixel readback. التنفيذ معلق، لا خفض شروط المطابقة ولا دعم ضغط مباشر مُثبت. تفاصيل README.


## Vulkan BC: raw roundtrip مطابق ومقارن Linux

- [46825319114/job143268826171](https://github.com/alwansan/raf/actions/runs/46825319114/job/143268826171) FAIL: raw224/224 bytes (192 RGBA8+32 BC)، RGBA8 pixels96/96؛ BC96/96 صفرية،88 مخالفة. split upload لم يصلح القراءة، guards سليمة. لا فقد raw bytes مثبت أو علة driver نهائية. Smoke46825318985 6/7 والفيديو جارياً.
- مقارن Linux x86_64 lavapipe مستقل بنفس مصدر C/GLSL المثبت، نفس parser، تسجيل SPIR-V parity، لا Android أو ARM64؛ التنفيذ معلق. لا تغيير اختبارات Android أو أصل اللعبة. تفاصيل README.


## Vulkan BC: Linux PASS ومقارنة Android Lavapipe

- [46826475679/job143272679628](https://github.com/alwansan/raf/actions/runs/46826475679/job/143272679628) SUCCESS: نفس C/GLSL وSPIR-V وheader، native llvmpipe 12/12 routes، raw224/224، RGBA8 96/96، BC1 64/64، BC3 32/32. Android SwiftShader raw224/224 لكن BC 8/96. Smoke46826475575 و46825318985 7/7. فرق بيئة مؤكد لا علة جذرية نهائية.
- Android `-gpu lavapipe` comparator جديد، نفس source/SPIR-V pins وoracle، actual backend gate؛ التنفيذ معلق. لا تغيير المحاكي الافتراضي أو دليل هاتف/أصل اللعبة. تفاصيل README.


## Android Lavapipe PASS ومصفوفة BC3 متعددة Mip

- [46827847902/job143277260454](https://github.com/alwansan/raf/actions/runs/46827847902/job/143277260454) SUCCESS: Android llvmpipe LLVM21.1.8، نفس executable/SPIR-V تماماً،12/12 routes، raw224/224، RGBA8 96/96 وBC96/96؛ Smoke7/7. بديل مختبري مثبت لهذه الـfixtures، لا هاتف أو أصل اللعبة.
- BC3 array مؤلف layer2/mip3، 7×5/3×2/1×1، RGBA8 مرجعي، raw528B و84 normal+84 wrong layer+12 wrong mip+84 restored لكل صيغة. الحساب تحقق، التنفيذ معلق. تفاصيل README.


## BC3 array PASS ومرحلة fragment alpha

- [46829177501/job143281677161](https://github.com/alwansan/raf/actions/runs/46829177501/job/143281677161) SUCCESS: Android Lavapipe، 12 uploads/528 raw bytes،40 cases، لكل صيغة 84 normal/84 layer/12 mip/84 restored، guards سليمة. Smoke7/7.
- BC3 array fragment/straight alpha raster مؤلف مع RGBA8 مقابل، 7×16 لكل صيغة، ضوابط no-blend/opaque/wrong-layer/mip/no-draw، حساب CPU ناجح والتنفيذ معلق. لا Fire34 أصلي أو هاتف. تفاصيل README.


## BC3 fragment alpha PASS وfractional LOD

- [46830573438/job143286327662](https://github.com/alwansan/raf/actions/runs/46830573438/job/143286327662) SUCCESS: Android Lavapipe، 14/14 حالات رسم و224/224 بكسل max_error0، no-blend/opaque black4 لكل format، normal/restored black0. Smoke6/7 والفيديو جارٍ عند الفحص. لا Fire34 أصلية.
- [تسليم BC](BC_BACKEND_HANDOFF_AR.md) للعملاء؛ اختبار fractional LOD0.25/1.25 وbilinear/trilinear جديد، raw528B،40 cases/640 pixels، الحساب مرجعي ناجح، GPU pending. لا تغيير GT أو الهاتف.


## BC3 fractional LOD PASS وsRGB

- [46831901891/job143290785706](https://github.com/alwansan/raf/actions/runs/46831901891/job/143290785706) SUCCESS: Android Lavapipe، 40/40 cases و640/640 pixels max_error1، raw528/528، guards سليمة. Smoke46831901529 و46830573350 7/7. [خلاصة BC](BC_BACKEND_HANDOFF_AR.md) محدثة.
- sRGB/UNORM في BC3 وRGBA8 بنفس البايتات، 10×16 observations مع late-decode control وalpha parity، الحساب ناجح، التنفيذ معلق؛ لا دليل أصل أو هاتف.


## BC3 sRGB PASS وNormal AG مباشر

- [46833268046/job143295350097](https://github.com/alwansan/raf/actions/runs/46833268046/job/143295350097) SUCCESS: 160/160 samples، 80/80 BC/RGBA pairs max_error0،64/64 alpha pairs، raw160B مطابق، late decode12/16 rejected لكل storage. Smoke6/7 والفيديو جارٍ عند الفحص. [خلاصة BC](BC_BACKEND_HANDOFF_AR.md) محدثة.
- direct BC3 AG normal/light على Vulkan بدل CPU decode، 4 formats و12 cases/192 samples، ضوابط R/G/Z/sRGB، الحساب مستقل ناجح، التنفيذ معلق؛ لا أصل اللعبة أو هاتف.


## Direct BC3 AG PASS وindexed tangent frame

- [46834648328/job143299977217](https://github.com/alwansan/raf/actions/runs/46834648328/job/143299977217) SUCCESS: 192/192 samples،96/96 BC/RGBA pairs max_error0،128 negative normal/light rejects، raw160B مطابق. Smoke6/7 والفيديو جارٍ عند الفحص، السابق7/7. [خلاصة BC](BC_BACKEND_HANDOFF_AR.md) محدثة.
- indexed mesh tangent graphics مؤلف مع BC3/RGBA8، 8 vertices/12 indices/stride44، 6×16 cases لكل صيغة، CPU separation ناجح، التنفيذ معلق. لا أصل اللعبة أو nonuniform hierarchy أو هاتف.


## Indexed BC3 tangent PASS وreflected nonuniform transform

- [46836072120/job143304718618](https://github.com/alwansan/raf/actions/runs/46836072120/job/143304718618) SUCCESS: 12/12 graphics cases،192/192 pixels،96/96 BC/RGBA pairs max_error0، Smoke7/7. [خلاصة BC](BC_BACKEND_HANDOFF_AR.md) محدثة.
- model scale(-1,0.5,2) وinverse-transpose/handedness/tangent، indexed BC3/RGBA8،12×16 cases و6×16 pairs، JS separation ناجح، Vulkan pending؛ لا original hierarchy أو هاتف.


## Reflected nonuniform BC3 PASS وVulkan shadow

- [46837530945/job143309567102](https://github.com/alwansan/raf/actions/runs/46837530945/job/143309567102) SUCCESS:12/12 cases،192/192 pixels،96/96 BC/RGBA pairs max_error0،Smoke7/7. [خلاصة BC](BC_BACKEND_HANDOFF_AR.md) محدثة؛ الدفعة المؤلفة مكتملة ضمن حدودها.
- Vulkan shadow depth writer D16/D32، actual compare sampler و4 taps مقابل manual PCF، 6 depth images و14×16 cases؛ الحساب المستقل ناجح، التنفيذ معلق. لا ظل أصلي أو هاتف، لا تعديل GT.


## Vulkan shadow PASS وdepth copy

- [46839166894/job143315049866](https://github.com/alwansan/raf/actions/runs/46839166894/job/143315049866) SUCCESS: D16/D32،6 rendered depth images،14/14 cases و224/224 pixels max_error0،PCF/manual controls سليمة. Smoke6/7 والفيديو جارٍ عند الفحص.
- Vulkan actual depth copy مؤلف،18 copies/6 images/20×16 observations،960 raw bytes/672 exact-copy parity bytes،3 shaders/SPIR-V reused مع SHA gates،الحساب ناجح والتنفيذ معلق. لا أصل/Unity/هاتف.


## Depth copy: تصحيح manifest

- [46840525868/job143319671617](https://github.com/alwansan/raf/actions/runs/46840525868/job/143319671617) FAILURE قبل C/runtime: اسم comp غير موجود في SHA manifest رغم نجاح3 source pins؛ Smoke46840525803 و46839166693 7/7. لا depth copy نتيجة.
- تصحيح مسار واحد إلى vk_shadow_probe.comp؛ 6/6 JS manifest controls، C/shaders/7 SHA gates/workflow/validation unchanged؛ التنفيذ المصحح معلق.


## Vulkan depth copy PASS وperspective depth/foam

- [46841829913/job143324141185](https://github.com/alwansan/raf/actions/runs/46841829913/job/143324141185) SUCCESS:7/7 shader pins،18/18 copies،20/20 cases و320/320 readbacks max_error0،960 raw bytes و672 byte-exact copy parity،استقلال الوجهة بعد تغيير المصدر،Smoke7/7.
- forward/reversed Z depth attachment D16/D32 وauthored perspective depth/gap/foam consumer؛ 14 cases/224 observations و4 paired comparisons،JS oracle ناجح،التنفيذ معلق. لا أصل/Unity/هاتف.


## Perspective depth/foam PASS وFFT512

- [46843536523/job143329934706](https://github.com/alwansan/raf/actions/runs/46843536523/job/143329934706) SUCCESS:4 depth images،14/14 cases،224/224 readbacks،64/64 derived pairs exact،max_error1،Smoke7/7.
- FFT512 authored inverse unnormalized،4 formats،2 storage passes وsampled consumer،4 sparse impulses،wrong-binding/partial column/restored،JS radix2 reference5632 max_error0،planned4194304 pixels و8388608 paired complex image samples. التنفيذ معلق، لا original FFT أو Unity/هاتف.


## FFT512 PASS وnon-quarter spectrum update

- [46845337232/job143336057579](https://github.com/alwansan/raf/actions/runs/46845337232/job/143336057579) SUCCESS: four formats،16/16 cases،4194304 pixel pairs/8388608 complex image samples،max_milli0،wrong consumer262144/partial column512 rejected لكل format،Smoke6/7 والفيديو جارٍ.
- FFT512 six non-quarter impulses/two spectral frames/reused images،stale no-dispatch/wrong direction/restored،direct DFT oracle و26624 JS radix2 comparisons،stable negative sets262130/261752،half tolerance0.025/full0.0002،20 cases/5242880 pixels planned؛ runtime pending. لا أصل/Unity/هاتف.


## FFT512 phase PASS وperiodic surface consumer

- [46846932497/job143341493849](https://github.com/alwansan/raf/actions/runs/46846932497/job/143341493849) SUCCESS: four formats،20/20 cases،5242880 pixels/10485760 complex image samples،max error half≤0.010204/full≤0.000004،stale262130/wrong direction261752 stable detects لكل format،Smoke7/7.
- exact phase producer reused،frame1 height field،repeat/clamp/nearest/axis controls،normal and authored curvature foam signal،5 samples per pixel،JS full-grid oracle stable populations2459/261672/180576،planned20 cases/5242880 pixels/1048576 exact restoration،runtime pending؛ لا RAFT water shader/Unity/هاتف.


## FFT512 periodic surface PASS وSmoke snapshot gate

- [46848706948/job143347517400](https://github.com/alwansan/raf/actions/runs/46848706948/job/143347517400) SUCCESS:20/20 cases،5242880 pixels،26214400 tap requests،1048576 exact restored،max_error half0.009515/full0.000003،all stable negatives detected. لا شيدر ماء أصلي أو هاتف.
- Smoke46848706817/job143347517771 failed translated Vulkan at missing green frame marker after red and backend printed; no proven log loss/race. Add same-snapshot completeness gate within existing75 polls, explicit failure and original criteria unchanged; JS controls13/13، actual Bash selftest and CI pending (local shell transport failure). Other five jobs passed،video still running last check. لا تغيير في native ARM64 policy.


## Smoke snapshot gate PASS وVulkan ambient/fog

- [46850189918](https://github.com/alwansan/raf/actions/runs/46850189918) SUCCESS7/7،3×13 actual Bash controls،translated Vulkan32 readbacks وshader32+16 control؛ historical failure retained،cause missing log not established.
- New Vulkan RGBA8 UNORM/SRGB cube consumer،6 faces×3 mips،36 uploads/1008 raw bytes،ambient/reflection/fog controls،16×48 paired output observations،JS stable separation counts validated،runtime pending؛ no original scene/Unity/device.


## Ambient/fog PASS وHDR cube

- [46851891419/job143358431140](https://github.com/alwansan/raf/actions/runs/46851891419/job/143358431140) SUCCESS:36 uploads،1008 raw bytes،16/16 cases،768/768 paired observations،96 exact restored،max_error1،Smoke7/7.
- New HDR RGBA16F/RGBA32F cube direction/rotation/nearest spatial+linear mip/exposure and authored tone-map،JS half504/504 and stable counts validated،14×48 planned،3024 raw bytes،96 restored. Actual runtime pending،no original skybox provider/Unity/device proof.


## HDR cube PASS وتسليم الدفعة الرسومية — 2 ديسمبر 2026

- [46853656362/job143364508820](https://github.com/alwansan/raf/actions/runs/46853656362/job/143364508820) SUCCESS على `12b98a5b5a37dc8166a49cbc47fa600814967d4f`: emulator37.3.10.0 build16970787/KVM usable، llvmpipe LLVM21.1.8 Vulkan1.3.0، host=guest SHA256 `33d1f229da3362aa8a90532d79b9e63cebb0ad7cbd466e3471f13c2659f8d7e9`. RGBA16F/RGBA32F admissions2/2،36 uploads،3024 raw bytes+616 guard bytes exact،14×48=672 samples all raw/composed/guard/restoration_bad0،HDR>1 in672/672،96 restored bit-exact،max_micro1. Per format stable controls40/46/6/48/48 all detected،raw changed48/48/48/0/0. Artifact15590570930 metadata SHA256 `458d0b95b3fbc4e9bd7ab8c0de9ecc4756d285e4f8626c4eb1bde13a8dec8b24` ZIP not verified. Smoke46853656224 7/7. لا original sky/Unity/phone.
- [GRAPHICS_HANDOFF_AR.md](GRAPHICS_HANDOFF_AR.md) يجمع ثمانية actual run receipts بعد إعادة قراءة metadata/logs/artifact metadata ونتائج Smoke،134 حالة و14,682,272 ملاحظة عبر scopes مختلفة،22 format admissions،JSON مضمّن مع حدود كل نتيجة. Smoke46848706817 historical FAILURE6/7،recovery46850189918 7/7. لا تشغيل جديد أو تغيير مسارات workflow؛ توثيق فقط، لا إغلاق G4/G6 ولا ادعاء استعادة اللعبة. GT ومختبر المرئيات يستطيعان قراءة هذا المرجع اختياريًا؛ لا رسائل مباشرة أو تعديل فروعهما.


## View-relative mip/layer and one-subresource update

- New authored RGBA8/BC3 view-relative addressing, full and restricted views, textureSize/textureQueryLevels, one absolute layer1/mip1 mutation then restoration. JS oracle validates baseline wrong views6/6, changed raw bytes18/16, payload/guards; 52 cases/570 samples/1584 raw bytes planned, 488 unchanged update bytes. Actual runtime pending. No original texture or phone proof.


## View update PASS وdynamic material binding

- [46856844931/job143375494477](https://github.com/alwansan/raf/actions/runs/46856844931/job/143375494477) SUCCESS:52/52 cases،570 pixels،1584 raw bytes،42 alias observations،488 untouched bytes،all meta/guard checks pass،Smoke7/7.
- New authored two-draw Vulkan material diagnostic: RGBA8/BC3 distinct views/sets + three aligned dynamic UBO records،wrong set/offset/swap/decoy/reverse order/restoration،JS oracle rejects0/8/8/16/8/0/0؛ planned14 cases/224 pixels/28 draws،runtime pending. No original material/Unity/phone proof.


## Dynamic material PASS وsame-module specialization variants

- [46858575494/job143381486584](https://github.com/alwansan/raf/actions/runs/46858575494/job/143381486584) SUCCESS:14/14 cases،224 pixels،28 draws،2 vertex pins،UBO align16/stride32、reverse/restored exact،Smoke7/7.
- New same-module Vulkan specialization fixture: four pipeline tuples per format،same layout،descriptor retention vs explicit rebind،four draws per case،JS oracle rejects0/8/16/16/0/0/0؛ 14 cases/224 pixels/56 draws planned. Runtime pending. No original Unity keywords or device proof.


## Specialization variants PASS وHDR bloom pyramid

- [46860167340/job143387036698](https://github.com/alwansan/raf/actions/runs/46860167340/job/143387036698) SUCCESS:14/14 cases،224 pixels،56 draws،8 pipelines،max_error0،rebind/reverse/restoration exact،Smoke7/7.
- New RGBA16F/RGBA32F authored compute-only bloom: 8×8/4×4/2×2 actual images،threshold before downsample،bilinear two-level composite،alpha preserved؛ order/clamp/wrong-coarse/disabled/restored controls،JS stable counts0/64/64/60/64/0،planned12 cases/768 positions/3072 vec4 observations،runtime pending. No original Unity Bloom or device proof.


## Bloom pyramid PASS وHDR raster output

- [46862090322/job143393732428](https://github.com/alwansan/raf/actions/runs/46862090322/job/143393732428) SUCCESS:12/12 cases،768 positions،3072 vec4 observations،30 producer dispatches،128 restored،max_micro0،Smoke7/7.
- New actual color attachment consumer using pinned Bloom producer and vertex shader; RGBA16F/RGBA32F -> UNORM/SRGB manual vs hardware encode; transfer/clamp/bloom/alpha/exposure controls،JS stable counts verified،28 cases/1792 pixels/28 draws planned. Runtime pending،not original PostFX or native phone.


## HDR raster output compile correction

- [46863781512/job143399644276](https://github.com/alwansan/raf/actions/runs/46863781512/job/143399644276) FAILURE before guest،5 shader identity pins passed،5 C compile errors due to `VK` macro shadowing `Raster *r`،Smoke7/7. Not Vulkan rendering failure.
- Rename macro-local status only; exact reverse substitution verified. Local C11 mock old rejected5/5, corrected compiled/executed both success and failure (5 calls each, single evaluation), full Android compilation/raster pending. No acceptance/shader/workflow changes or original game claim.


## HDR raster output PASS وtemporal histogram exposure

- [46865205439/job143404637094](https://github.com/alwansan/raf/actions/runs/46865205439/job/143404637094) SUCCESS:28/28 cases،1792 pixels،28 draws،128 target parity/256 restored،max_error0 UNORM/1 SRGB،Smoke7/7،5 shader pins. Prior compile failure preserved.
- New authored GPU temporal exposure: exact pinned clear/gather producer،partial-bucket trimmed ranks،three-frame persistent state،no-trim/reset/rate/stale/restored controls،JS independent reference verified،6 sequences/18 frames/1152 bin observations/5491 gathered samples planned. C/GLSL/Android pending؛ not original EyeAdaptation or phone proof.


## Temporal exposure PASS وexact-binary backend comparator

- [46867351190/job143412109292](https://github.com/alwansan/raf/actions/runs/46867351190/job/143412109292) SUCCESS SwiftShader:6/6 cases،18 frames،1152 bins،5491 samples،224 restored words،max_micro1،Smoke7/7.
- Lavapipe comparator prepared: exact same source/SPIR-V/header/executable (9 SHA pins), unchanged strict oracle and controls, 18 rounded exposures within2 micro of observed SwiftShader reference; no full float bit parity claim. Actual backend comparator pending. No original game/phone evidence.
