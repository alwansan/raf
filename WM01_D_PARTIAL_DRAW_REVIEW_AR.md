# مراجعة الرسم الجزئي وتبعيات WM01 D — 4 ديسمبر 2026

## دليل التنفيذ الجديد

[47245455498/job144747458823](https://github.com/alwansan/raf/actions/runs/47245455498/job/144747458823) FAILURE/INCONCLUSIVE على af4249a43405؛ 3/3 staged وEditor exit0، لكن شرط المساهمة المرئية لم يتحقق للحالة0. الحالتان1/2 OBSERVED، 18 captures مقبولة لكل حالة (36 إجمالاً)؛ 2307 و4023 بكسل متغير عبر منظورين لكل حالة، إجمالي6330؛ chromatic B=2008 و3021 (5029 إجمالاً) مقابل0 في A/A2. هذه أعداد ملاحظات عبر المناظير لا عدّ بكسلات فريدة في اللعبة. clear/repeat/A2 exact وفق المدقق، no magenta-like في الحالتين. الحالة0 لها 0 contribution في A/B/A2 عبر كلا المنظورين، لا خطأ Editor مسجل؛ لا سبب مثبت. لا native material binding أو Android Player أو full scene dependency proof.

[47246888882/job144752313174](https://github.com/alwansan/raf/actions/runs/47246888882/job/144752313174) SUCCESS على78b48ccf2b74: 3 ordered edges و3 submeshes، geometry exact، 2 unrelated materials؛ 18 slots =5 exact pointer+UV و13 null، numeric/keywords exact، 3 RAW_MATCH و2 SOURCE_DECLARED_UNPACK_MATCH، 5 source streams staged، 0 missing provider files/bytes بحسب نطاق texture census. لكن كلا الشيدرين source_shader_trace_missing_or_ambiguous، executable/closure false. لا يُعامل غياب ملفات إضافية للـtextures كإثبات توفر كل تبعيات الشيدر. افصل zero/multiple trace rows، exportability، source class48 owner/pathID، reverse export tuple collision، physical target وdummy/non-dummy قبل أي رسم متعدد المواد. لا تخمين أسماء أو حذف مواد.

## تضييق عائق الحالة0 — تحليل رياضي للمصدر فقط

[Wm01DSingleMaterialDraw.cs](https://github.com/alwansan/raf/blob/af4249a4340530e24cad1269f27e3642bb70cb10/tools/white_mesh_batch/Wm01DSingleMaterialDraw.cs) يختار كاميرا orthographic، aspect1، orthographicSize=1.25*r، ومركز الهدف هو renderer.bounds.center، حيث r=طول extents. بعد الكاميرا=3*r+1، near=max(0.001,0.01*r)، far=10*r+1، مع 0.001<r<100000. في الحساب المثالي، كل نقطة داخل AABB تقع داخل كرة نصف قطرها r. في إحداثيات الكاميرا، إزاحتا x/y لا تزيدان عن r، والعمق يقع في [2*r+1,4*r+1]. لذلك:

- هامش الجوانب 0.25*r موجب.
- هامش near = 2*r+1-max(0.001,0.01*r) موجب.
- هامش far = 6*r موجب.

اختبرت الحسابات أيضاً بسبعة أنصاف أقطار اصطناعية في الحدود. هذا ليس قياس bounds الفعلية ولا إثبات rasterization؛ يفترض مركز/تحويلات finite صحيحة وأن bounds تحيط بالمجسم وأن camera projection/transform يطابق المصدر، ولا يستبعد أخطاء precision أو clipping أو occlusion أو degenerate geometry أو culling أو shader discard أو مساواة اللون بالخلفية. لا دليل كافٍ لتوسيع زاوية الكاميرا عشوائياً وحدها.

### اختبار متابعة مقترح للحالة0 وحدها

أولاً احفظ قياسات آمنة لمركز/extent finite وCamera.WorldToViewportPoint لزوايا bounds (ملخص min/max/count فقط)، GeometryUtility.TestPlanesAABB، layer/cullingMask وrenderer enabled/active/forceRenderingOff، imported GetSubMesh descriptor مقابل الأصل، valid index/vertex population وnondegenerate projected triangles دون نشر هندسة الأصل. سجل useOcclusionCulling ولا تغيره في A الأساسي. إذا كانت الهندسة داخل frustum ولا مساهمة، نفّذ ضابطاً تشخيصياً منفصلاً opaque unlit ثنائي الوجه على نفس mesh/transform/camera في مشهد خاص، أو disable occlusion كمتغير وحيد إذا كان ملائماً؛ لا تعدل المواد في مسار A/B/A الأصلي، لا تجعل ضابطاً مؤلفاً إصلاحاً ولا تعالج الحالة بتبديل mesh. إن نجح الضابط افصل visibility/raster عن pass/cull/alpha، وإن فشل افحص هندسة/تحويلات/تقديم draw. ابقَ على exact A/B/A والمصدر والملفات غير المستهدفة دون تغيير؛ لا إعادة للحالتين الناجحتين لمجرد هذا العائق.

## حالة التكامل

GT صحح wrapper في fed5cc0eec7f: أصلي pinned → Mesh → Compute → Script، ثم patch دون إعادة compose؛ [47248314777](https://github.com/alwansan/raf/actions/runs/47248314777) completed عند القراءة، لا نتيجة lineage فعلية مثبتة هنا. WM01 native clone binding [47248292778](https://github.com/alwansan/raf/actions/runs/47248292778) جارٍ عند القراءة؛ لا تجمع PASS للـnative mip مع الرسم الجزئي كدليل native draw. لا مرشح Android مؤهل.

[إيصال السجلات العامة](qa/evidence/wm01_partial_draw_multi_47245455498_47246888882.json): تدقيق مستقل للأعداد والـartifact metadata/upload digests؛ لم أفتح ZIP أو أعد قراءة frames الخاصة. لا تعديل للفروع المرجعية أو XAPK.
