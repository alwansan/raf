# مراجعة فشل تركيب Script Lineage في GT — 4 ديسمبر 2026

## GT_SCRIPT_LINEAGE_COMPOSITION_ORDER

[47247235477/job144753498759](https://github.com/alwansan/raf/actions/runs/47247235477/job/144753498759) FAILURE على `395993a5370dcf9a6bc867fb9cc9a4460602f036`. آخر مجموعتي اختبارات lineage (7) وaudit (6) ناجحتان، ثم فشل preflight في add_mesh_lineage عند فحص Git blob المثبت، برسالة `Pinned W1 helper changed; refusing Mesh trace composition`. توقف قبل فحص مساحة القرص وجلب ZIP2 وبناء exporter. أوامر التنظيف مرصودة؛ لا نتيجة أصلية أو Unity أو dispatch. خطة47247235303 وحارس runner47247235313 ناجحان.

السبب المحدد من المصدر، وليس تغيراً مثبتاً في ملف W1 على GitHub:

- [workflow](https://github.com/alwansan/raf/blob/395993a5370dcf9a6bc867fb9cc9a4460602f036/.github/workflows/raft-gt-full-nonfft-script-lineage.yml): يستدعي في preflight `add_compute_lineage(add_mesh_lineage(script_helper(base)))`.
- [wrapper](https://github.com/alwansan/raf/blob/395993a5370dcf9a6bc867fb9cc9a4460602f036/scripts/gt_patch_compute_script_lineage.py): يتحقق script_helper أولاً من blob W1 الأصلي، ثم يضيف شرط Class115 وتعريف متغير البيئة. يكتب الناتج المعدل إلى helper مؤقت ويمرره إلى patch مع mesh_lineage=True.
- [patcher](https://github.com/alwansan/raf/blob/395993a5370dcf9a6bc867fb9cc9a4460602f036/scripts/patch_export_lineage.py): add_mesh_lineage يتطلب blob W1 الأصلي قبل إدراج Mesh trace. كلا المسارين (preflight والـwrapper) سيصطدمان بالحارس لأن المدخل تغير عمداً قبل الفحص. إبقاء الحارس صحيح وضروري.

## فحص تركيب نصي مستقل

أُعيدت عمليات الاستبدال من الملفات المثبتة باستخدام JavaScript في هذه المراجعة؛ لم أشغّل Python الأصلي أو مترجم C# أو exporter.

| الملاحظة | النتيجة |
|---|---|
| حجم نص W1 قبل التعديل (ASCII) | 4042 |
| حجم النص بعد إدراج Script قبل Mesh | 4243 |
| عدد anchors للحلقة قبل Mesh | 1 |
| بعد Mesh | 2 |
| anchor داخل Capture الرئيسية وحدها | 1 |
| تعديل Script بعد Mesh وCompute، محصور في Capture الرئيسية | نجح نصياً |
| إزالة تعريف Script وشرطه تعيد النسخة Mesh+Compute حرفياً | نعم |
| CaptureMeshes وبقية النص بعده لم يتغيرا بإضافة Script | نعم |
| شرط Class115 وشرط Class72 يظهران مرة واحدة لكل منهما | نعم |

مهم: لا يكفي تبديل ترتيب الاستدعاءات الحالي حرفياً؛ script_helper نفسه يشترط blob الأصلي وanchor واحداً للـforeach، بينما Mesh يضيف حلقة ثانية. يجب أن يتم التحقق من W1 قبل أي تعديل، ثم compose Mesh من الأصل المثبت، ثم Compute، ثم Script opt-in على Capture الرئيسية تحديداً. افصل دالة إثبات الأصل عن دالة تحويل النص المشتق مع عقد inverse/pins واضح. يظل فحص ProjectExporter.cs/YAML hex/override وكتابة checkout مؤقتة حصراً؛ يمكن دمج خيار script_lineage صريحاً داخل patcher بعد مسارات التركيب الحالية. لا تسمح بإدخال helper مشتق غير موثوق ولا تعيد تثبيت SHA للمدخل المعدل لتجاوز guard. لا تدع wrapper يصنع ملفاً معدلاً ثم يستدعي patch بالمسار القديم.

الضوابط المقترحة قبل full export: W1 أصلي يمر ونسخة معدلة مسبقاً تُرفض؛ Mesh+Compute مطابق للقديم دون opt-in؛ Script opt-in يضيف 115 دون تغيير قائمة 21/48 أو اختيارات 28/84/89/117/187 و72؛ اختبر الأربعة تراكيب Compute/Script تشغيل/إيقاف، مع texture flag مستقلاً؛ كل تعريف وشرط في Capture الرئيسية مرة واحدة، عدم تغيير CaptureMeshes، instance واحد، anchor مبهم يُرفض، إزالة الإضافة تعيد bytes السابقة بالضبط؛ اختبر المسار التنفيذي wrapper نفسه على checkout اصطناعي مضبوط قبل جلب المصدر. بعد نجاح ضوابط التركيب والبناء فقط أعد تشغيل full lineage وأبق source-authentication/tuple/metadata gates كما هي.

هذا اقتراح مصدري للعامل GT وليس رقعة مطبقة أو إثباتاً لنجاح البناء. لا تعديل لفرع GT، لا موارد خاصة منشورة، لا مرشح Android.

## حالة WM01

[47245455498](https://github.com/alwansan/raf/actions/runs/47245455498) single draw و[47246888882](https://github.com/alwansan/raf/actions/runs/47246888882) multi-material dependency census جاريان عند الرصد؛ additive47246888707 ناجح على78b48ccf2b74. اختبار native mip السابق مثبت وليس ربط native بالمادة. لا إعادة لاختبارات Cache أو XAPK.
