# WM01 — تسليم مرشح الإصلاح إلى GT والمختبر البصري (4 ديسمبر 2026)

**مرجع GT للقراءة:** `589d61c685bd58586a098de9589085eb8b059e4e`، لا تعديل عليه. **مرجع تجربة الرسم:** [47396796945 / job145264362722](https://github.com/alwansan/raf/actions/runs/47396796945) على `c80f2e3399de1c79615d4df57bd9b55d51d0b614`، [الإيصال الكامل الآمن](actual-47396796945.json).

- نتيجة مؤكدة: Android API30 x86_64 Vulkan lavapipe، 17/17 ارتباطات mesh/material ظاهرة وملونة في 34/34 منظور، 136/136 إطار مع تطابق repeat وempty rollback. 12/12 BC textures و134 mips، 6524 نقطة مصدر +170 calibration صفر mismatch، 29 روابط texture+UV وقت التشغيل. 76998 بكسل contribution: 58084 chromatic،18892 neutral dark،22 near-white منها12 exact white،0 magenta-like. جميع الحالات تمثل 1771 source instances لا تشغيل 1771 renderer. حالة multi واحدة مؤجلة. لا دليل هاتف أو اللعبة الأصلية أو baseline A/B game، ولا قبول GPU readback الأصلي غير المقروء. 
- إعادة إنتاج مستقلة: [.github/workflows/raft-white-mesh-direct-source-cohort.yml](../../.github/workflows/raft-white-mesh-direct-source-cohort.yml)، ZIP2 manifest المثبت، المصدر والمخرجات الأصلية داخل runner فقط. Shader48 الأصلي 58 programs،33 VS/FS routes،16 properties،12 native textures/5 material diagnostic reconstructions/15 normalized readable diagnostic meshes. لا تستبدل مجسمات اللعبة بهذه التشخيصية.
- الخطوة العملية للدمج: في **نفس run** الذي يعيد توليد الحزمة الخاصة (ومن الآن source-keys.json داخلي)، استخدم ExportedProject جديد مع W1 وB02 من نفس export instance. [wm01_direct_export_bridge.py](../../tools/white_mesh_batch/wm01_direct_export_bridge.py) ينشئ private preimage plan فقط للـShader48 GUID الحقيقي و5 Materials و12 Texture2D و29+16 slots وUV. لا نشر للخطة أو الهويات. أي اختلاف يوقف القبول. الاستدعاء: `python3 -B -m tools.white_mesh_batch.wm01_direct_export_bridge --private gt-rank2-bundle-private --project /private/ExportedProject --w1 /private/w1.json --b02 /private/b02.json --plan /private/wm01-join.json --out /private/wm01-join-safe.json --run-id RUN-ATTEMPT`.
- مطلوب قبل التركيب: full same-export proof عبر [D verifier](../../tools/white_mesh_batch/active_scene_five_materials.py) مع renderer trace، numeric, geometry, full fanout، ثم [native ABA](../../tools/white_mesh_batch/d_native_binding.py) و[transfer](../../tools/white_mesh_batch/d_native_transfer.py) حسب البوابات القائمة. الحفاظ على shader .meta GUID، PNG الأصلية وغير المتأثرين، وsource-derived BC1/BC3 mips/sampler؛ لا تغيير شيدر بالاسم فقط. B46 والبوابات العامة غير مخففة. بناء APK داخلي للعبة الأصلية A/B/A بعد قبول GT، نفس المشهد/كاميرا/إضاءة، ضابط غير متأثر؛ اختبار ARM64 للمالك. لا XAPK حتى اكتمال G0–G6.
- العائق الحالي: لا ExportedProject حقيقي متاح من تجربة الرسم الخاصة (حُذف في cleanup)، ولا trace حديث للدمج، ومسار AssetRipper الدقيق السابق محجوب عند feed 502/522. لا ادعاء تطبيق التعديل داخل المشروع. GT يملك الدمج، هذه الفرع يقدم الأدلة والآلية. لا تكرر تجربة الرسم الناجحة دون غرض جديد.


## تحديث مسار خرائط Normal — 8 ديسمبر 2026

هذه أدلة إضافية للدمج، وليست إذناً بتغيير تنسيق جميع الخامات أو استبدال مجسمات اللعبة. مسار تسليم الشيدر والمجسمات السابق أعلاه باقٍ.

| البوابة | الإيصال المثبت | النتيجة |
|---|---|---|
| مقارنة المصدر BC3 وETC الفعلي | [47592442469](actual-47592442469.json) | أربع خامات Normal/41 mip/3,233,108 texel؛ 41,976 نقطة ETC تتجاوز 32/255 في مقياس R*A وG |
| ترميز ASTC المستقل | [47941863214](actual-47941863214.json) | Packed ASTC4x4: 3,233,216B و3 نقاط تتجاوز العتبة؛ ASTC6x6: 1,451,104B و1,501 نقطة؛ RGBA32 المرجعي 12,932,432B |
| بناء حزمة Android الأصلية المشتقة | [47943374367](actual-47943374367.json) | حفظ 8/8 خامات و82/82 mip والبايتات والـsampler دون اختلاف |
| قراءة Vulkan الفعلية على المحاكي | [47944938275](actual-47944938275.json) | Unity 2021.3.45f2، Android API30 x86_64 lavapipe؛ 3,880 نقطة/15,520 قناة، صفر خارج هامش 1/255+1e-5؛ لا إثبات تسريع ASTC عتادياً أو دعم الهاتف |

**مسار القبول التالي:** [47948106941](https://github.com/alwansan/raf/actions/runs/47948106941) يقارن ETC ثم RGBA32 packed ثم ASTC4x4 ثم ETC rollback على case2 الأصلي المشتق، مع 64 إطاراً وبيئة ثابتة. الحالة عند التحديث IN_PROGRESS؛ لا تُستنتج نتيجة المقارنة البصرية قبل الإيصال النهائي. حالة case2 تحتوي 39,712/41,976 من أخطاء ETC الكبيرة السابقة.

**عقد الدمج المقترح، بعد نجاح الرسم:**
1. إعادة استخراج المصدر داخل نفس run مع W1/B02 من instance واحد؛ تحديد Texture2D بمفتاح المالك/pathID الموثق، لا الاسم ولا الأبعاد وحدها. التحقق من BC3/linear/normal usage (12,0,3) والـmip chain الكاملة. لا نسخ الخامات الخاصة من artifacts أو نشرها.
2. استعمال ترميز ASTC4x4 packed المرشح فقط للمفاتيح التي ثبتت هويتها واستخدامها. الحفاظ على جميع قنوات المصدر، UV والـsampler والـmaterial links؛ التحقق من كامل fanout بما فيه المستهلكون خارج عينة الرسم قبل أي تعديل دائم. لا فرض swizzle جديد أو gamma أو إعادة توليد mips. لا تُغيّر ملفات PNG/.meta الأصلية أو معرفات المراجع دون معاملة نقل هوية موثقة.
3. ربط المخرجات الأصلية المشتقة بالـpreimage plan وحارس D/B46 وnative transaction الموجودين؛ اختبار نسخة مؤقتة قبل/بعد/رجوع، مع إثبات الاستيراد والـGUID/localID والمراجع الأصلية والملفات غير المستهدفة. الاحتفاظ بمسار RGBA32 المثبت كبديل مستقل إن تعذر دعم ASTC. ASTC4x4 ليس تنسيقاً مقبولاً للإنتاج بعد، ولا يُعامل 6x6 أو الضغط المختلط كبديل مكافئ بلا دليل.
4. مقارنة فعلية داخل لعبة Android بعد توفر مرشح GT قابل للتشغيل، مع ضابط غير متأثر وإعادة تحقق من shader/pass/keywords والهوية. فصل جودة الرسم عن دعم GPU، حجم الحمولة عن ذاكرة GPU وزمن الأداء، واختبار المحاكي البرمجي عن الهاتف الحقيقي. لا XAPK أو تعديل فرع GT من WHITE_MESH.

أدوات إعادة الإنتاج: [CPU](../../tools/white_mesh_batch/wm01_astc_normal_mip.py)، [native bundle](../../tools/white_mesh_batch/wm01_astc_normal_bundle.py)، [Vulkan oracle](../../tools/white_mesh_batch/wm01_astc_normal_gpu.py)، [raster contrast](../../tools/white_mesh_batch/wm01_astc_normal_scene_contrast.py). راجع أيضاً التدقيق المستقل في [سجل المختبر البصري Part3](https://github.com/alwansan/raf/blob/qa/android-visual-validation/qa/android-visual-validation/RESTORE_CONTINUATION_20261206_PART3.md)؛ يعترف بنتيجة Load ولا يثبت اكتمال اللعبة.
