# مراجعة دليل Mip الأصلي وعقد الرسم التالي — 4 ديسمبر 2026

## ما ثبت

- WM01 [47242984990/job144738085692](https://github.com/alwansan/raf/actions/runs/47242984990/job/144738085692): 12 Texture2D أصلية و134 mip، 17,476,520 بايت مضغوطة موثقة، 4 مزودي stream؛ 5 BC1 color و1 BC3 color و6 BC3 normal. 12/12 save/reload/raw/sampler/cleanup، 6,524 نقطة GPU و170 نقطة calibration دون قناة تجاوزت tolerance. جميع حالات GUID بعد الحذف cached_deleted_path (12/12) مع حارس الحذف الصارم. هذا يثبت أن الحالة موجودة في المحاولة الجديدة وليس سبب فشل المحاولة القديمة قطعاً. مصدر oracle [raw_match](https://github.com/alwansan/raf/blob/af4249a4340530e24cad1269f27e3642bb70cb10/tools/gt_top_engine_mip_import/audit.py) يستعمل tolerance=3/255 وتحويل linear إلى sRGB عند الحاجة؛ كلمة exact في الإيصال لا تعني bitwise pixel equality أو اختبار جميع البكسلات. قراءة GPU من Editor Vulkan وليست هاتف Android.
- GT [47244581867/job144744422545](https://github.com/alwansan/raf/actions/runs/47244581867/job/144744422545): 7/7 import/GUID/localFileId/meta، 10/10 kernels/workgroup/index observations؛ 5/5 source-key و5/5 export-key loads لنفس 5 objects، و2 path-only، و5 null baseline لكل تهجئة، fresh cleanup [7,7,7,5,5]. لا تفسير للـ2 غير المنضمتين على أنها unused؛ لا runtime binding/dispatch أو full scene import.

[الإيصال المستقل المجمّع](qa/evidence/original_restore_mip_resource_47242984990_47244581867.json) مستخرج من السجلات العامة للمحاولتين؛ لم أفتح ZIP أو أعيد حساب نقاط GPU الخاصة.

## تدقيق حدود اختبار D single draw الجاري

مصدر مثبت [af4249a43405](https://github.com/alwansan/raf/commit/af4249a4340530e24cad1269f27e3642bb70cb10)، [47245455498](https://github.com/alwansan/raf/actions/runs/47245455498) قيد التنفيذ عند المراجعة. لا نتيجة تنفيذية جديدة بعد.

1. [d_single_draw.py](https://github.com/alwansan/raf/blob/af4249a4340530e24cad1269f27e3642bb70cb10/tools/white_mesh_batch/d_single_draw.py) يختار 3 مواد مفردة، يستبعد حالة C والحالة متعددة المواد. ملاحظة mixed tuple/list السابقة ما زالت في المصدر لكنها ليست مسار هذه الحالات المفردة؛ لا تُعتبر مصححة أو سبب توقف مثبت.
2. قبل Editor توجد مقارنة submesh_ranges عبر contract.plan، لكن ناتج plan لا يُحفظ في spec. في [Wm01DSingleMaterialDraw.cs](https://github.com/alwansan/raf/blob/af4249a4340530e24cad1269f27e3642bb70cb10/tools/white_mesh_batch/Wm01DSingleMaterialDraw.cs)، MeshExact يقارن vertexCount/subMeshCount/indexFormat والـstride وبصمات vertex/index buffers. لا يعيد مقارنة indexStart/indexCount/topology/baseVertex/firstVertex/vertexCount للـSubMeshDescriptor نفسه بعد الاستيراد. ليست ملاحظة فساد فعلي؛ هذه فجوة في تغطية التحقق. أوصي بحفظ النطاق الموثق في spec، تحويل firstByte إلى indexStart بقسمة دقيقة على عرض الفهرس، ومقارنته بـ mesh.GetSubMesh(0) في A/B/A، مع ضوابط تغيير descriptor مع ثبات raw buffers. لا تُعدّل المحاولة الحالية ولا يُرفض نجاحها في نطاق الرسم التشخيصي المعلن.
3. stage_one يختار PNG ذات top-level semantics مثبتة؛ TextureShape يقارن GUID/ID والأبعاد وعدد Mip وsRGB. هذا لا يثبت أن lower mips المولدة من PNG هي البايتات الأصلية أو أن native Texture2D المثبتة في 47242984990 رُبطت بالمادة نفسها. لا تجمع نجاح الاختبارين لتعلن draw بالـnative mip chain. المسار التالي بعد نتائج الرسم: معاملة ربط أصلية موثقة لكل مادة على نفس export instance، تحقق PPtr/GUID/localID والـnative sampler والمحتوى وrollback، ثم A/B/A مستقل عند تثبيت المدخل. لا تبديل للـPNG أو فرض إعدادات mip تخمينية.
4. مقاييس الرسم تفرض repeat/clear/A2 exact ومساهمة مرئية في A وB؛ chromatic increase وchanged_pixels قياسات منفصلة وليستا شرط PASS لكل مادة. لا يُعامل PASS على أنه استعادة اللون حتى تُراجع الأعداد لكل حالة. البيئة إضاءة/كاميرا تشخيصية Editor، لا full game lighting أو Android Player.

## حالة المختبر

Smoke47242253379 PASS؛ two-pass47242253341 cancelled (translated-arm64 PASS، x86_64 cancelled)، ليس PASS كاملاً. آخر two-pass سابق47240506778 PASS. لا أستنتج سبب الإلغاء ولا أعيد اختباراً اصطناعياً مكافئاً لمجرد تحديث التوثيق. لا مرشح Android أصلي مؤهل بعد؛ الأولوية متابعة أدلة D وGT. لا تغيير في فروع المنتجين أو XAPK.
