# تشخيص تعارض سجلات شيدر السماء — 6 ديسمبر 2026

السبب المحدد من الاختبار [47614920190](https://github.com/alwansan/raf/actions/runs/47614920190/job/145972775663): source shader-only وsource shader+material يصلان إلى manifest/file/no-dependencies PASS ثم compiler_check FAILURE، ShaderUtil SPIR-V error1 وregister_conflict log1 لكل منهما. حزمة التحكم المؤلفة ناجحة. خامة الأصل native binary:6 ألوان و20 float مطابقات، saved order exact، بلا textures/ints/keywords. لا نعرف أي register/field تحديداً؛ لا نستنتج أن المشكلة حتماً packoffset أو حشو. عامل WM أطلق [compiler variants 47615680489](https://github.com/alwansan/raf/actions/runs/47615680489)، لا نكرر عمله.

[فاحص توزيع السجلات](qa/hlsl_register_layout_audit.py) commit `da4279eb76412eb99afc35cc24e54f017e8029c1` blob `1fd7eb279921821596243b77e2c37e644a8cd519`، [اختبارات](https://github.com/alwansan/raf/actions/runs/47615749939).

شغّله محلياً على ملف combined.hlsl الخاص الذي ولّده مسار الأصل، وعلى كل ملف stage منفصل إذا لزم:

```bash
python3 qa/hlsl_register_layout_audit.py /private/scratch/combined.hlsl
```

- يحسب بصمات مواقع 32-bit داخل كل cbuffer حسب packoffset، ويفصل تداخل payload عن تداخل reserved typed span (arrays/matrices/structs).
- يميز مشاركة حقول الحشو المصطنع (بحسب نمط أسماء معروف) عن الحقول الأخرى، ويسجل عدد الإشارات اللفظية خارج التصريحات، لا يثبت أن أي حقل غير مقروء أثناء التنفيذ.
- يسجل التداخل بين قيم register من النوع نفسه والـspace نفسه، والتصادم اللفظي بين أسماء الحقول في buffers مختلفة، دون اعتبار تساوي register بين b/t/s/u تعارضاً تلقائياً.
- التصريحات غير المدعومة أو implicit offsets أو الشروط المسبقة للترجمة لا تُعامل على أنها خالية من التعارض. سجل `explicit_layout_census_complete=false` يعني أن النتيجة جزئية. إذا كانت هناك تعاريف مرحلية شرطية افحص ملفاً preprocessed محلياً لكل مرحلة، دون نشره.
- لا يُخرج أسماء أصلية أو offsets أو نص الشيدر أو ملفات private. لا يعدّل الشيدر ولا يجيز إزالة padding أو إعادة توزيع السجلات. البصمة المحجوزة conservative؛ يجب مطابقتها مع رسالة المترجم الخاصة وSPIR-V الفعلي لتحديد السبب، والحفاظ على original offsets وresource names/types وIO ثم قياس Android runtime. نتيجة بلا تداخل لا تستبعد مشكلة DXC/Unity.

نجح [47615749939/job145975373432](https://github.com/alwansan/raf/actions/runs/47615749939/job/145975373432): 7 اختبارات مؤلفة، 5 خطوات ناجحة وHLSL_REGISTER_LAYOUT_CONTROLS_PASS. لم يُفحص شيدر الأصل بهذه الأداة بعد.
