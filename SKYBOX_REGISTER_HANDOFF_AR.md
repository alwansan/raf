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


## عائق إضافي مؤكد في تجهيز بدائل المترجم

[47616669238/job145978248350](https://github.com/alwansan/raf/actions/runs/47616669238/job/145978248350) SUCCESS سبع خطوات، اختبار الكود المثبت `b11f58f94c7e29d5144ab27dbe5b4dac0fd944fb` و4 blobs؛ استخرج فعلياً دالة combine_stages وتعابير join من AST دون تشغيل مسار الأصل. الدالة ترجع [shared list, vertex string, fragment string]. موضعا pair_compose وstage_guard يستعملان slice tail صحيحاً: تطابق تام. **موضع skybox_variants وحده** يوسّع النص vertex إلى حروف ويهمل fragment: exact_roundtrip=false، contains_vertex=false، contains_fragment=false. هذا عيب تجهيز مستقل عن register_conflict؛ لم تُنفّذ البدائل في Unity بسبب فشل staging السابق، ولا يثبت هذا الاختبار وحده أي predicate فشل في 47615680489.

التصحيح المقترح في `tools/white_mesh_batch/wm01_skybox_compiler_variants.py` داخل variants() عند إعادة بناء source:

```python
need(type(parts) is list and len(parts) == 3
     and isinstance(parts[0], list)
     and all(isinstance(x, str) for x in parts[0])
     and isinstance(parts[1], str)
     and isinstance(parts[2], str))
o["section_join_exact"] = source == "\n".join([*parts[0], *parts[1:]])
need(o["section_join_exact"])
```

لا تغيّر pair_compose أو stage_guard (هما صحيحان)، ولا تخفف شرط exact. أضف اختبار authored بثلاثة أقسام مختلفة + JSON roundtrip، ثم افحص phase الفعلية للأعمال الجارية قبل إعادة التشغيل. [اختبار المختبر](qa/skybox_stage_join_regression.py)؛ لا كتابة إلى فرع WM من المختبر ولا ادعاء حل register conflict.
