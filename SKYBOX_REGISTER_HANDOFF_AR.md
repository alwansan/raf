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


## تأكيد عائق التركيب من التشغيل الفعلي ومراجعة التصحيح — 6 ديسمبر

- [47616473789/job145977637767](https://github.com/alwansan/raf/actions/runs/47616473789/job/145977637767) و[47616493546/job145978619655](https://github.com/alwansan/raf/actions/runs/47616493546/job/145978619655): كلاهما FAILURE، 12 خطوة ناجحة بما فيها التنظيف، مرحلة `composer_sections` و`section_join_exact=false` مع `offline_pair_receipt_exact=true` و`source_owners_rehashed=true`، ValueError وexit2. تخطي Unity والقياس المستقل. بذلك يرتبط عيب join الذي أثبته المختبر بهذين التشغيلين الفعليين، لا يثبت سبب register_conflict الأصلي.
- راجع المختبر تصحيح العامل `3049e28f12131a6e7beb0de85a552c9e11b77a5a`، blob `14d5dfc1de87f07d7464981e7e6f49f0b3ff4e7e`، دالة join_sections تتحقق من القائمة/tuple والثلاثة أقسام ثم تستخدم slice tail الصحيح، وشرط المساواة التامة محفوظ. عامل WM أطلق [47617346597/job145980400418](https://github.com/alwansan/raf/actions/runs/47617346597)، عند المراجعة 4 خطوات ناجحة بينها controls الخمسة، تجهيز المحرر جارٍ. لا نتيجة actual variant بعد. لا تكرر التشغيل.
- [مدقق مستقل للنتائج المجمعة](qa/evidence/audit_wm01_skybox_variants.mjs) commit `6e90a0764a963465bc79a3ab8274aaa9ee1ee891` blob `f3767cf98a620f2faed9f4afff638c1fbc6fbbad`: 23/23 حالات مؤلفة ناجحة في V8، 2/2 إيصالات الفشل الفعلية من سجلات Actions تصنف PRE_COMPILER_SECTION_JOIN_FAILURE. أمر `node qa/evidence/audit_wm01_skybox_variants.mjs --self-test` أو `node qa/evidence/audit_wm01_skybox_variants.mjs stage.json layout.json`. يتحقق من ترابط المرشحين ومحاولات الإثبات، ويعيد حساب built/exact IO ومرشح serialized strict (يشترط أيضاً ترتيب الخامة/الوسوم/الحالة)، ولا يساوي اكتمال القياس بنجاح أي بديل، ولا يثبت GPU أو تشغيل اللعبة. تحقق بصورة منفصلة من run/job/head/steps وupload/API digest. لم تُفتح حزم ZIP الخاصة، ولا تعديل لفرع العامل.


## نتيجة البدائل الفعلية والتمييز التالي — 6 ديسمبر

- [47617346597/job145980400418](https://github.com/alwansan/raf/actions/runs/47617346597/job/145980400418) SUCCESS، head `3049e28f12131a6e7beb0de85a552c9e11b77a5a`، 5 controls و15 خطوة ناجحة. artifact15973719962 1364B SHA256 0493441bb3ee003ac9b644eb38f2df43b009f1d6181a079daa12d548461aacb0 تطابق سجل upload وAPI وrun/head/branch؛ ZIP لم يفتح. section_join_exact=true، إعادة إثبات المصدر السابق، 7/7 بدائل مقبولة offline، 4 DXC normalized exact و3 default comparison-only remap لـ7 Location في كل مرحلة. DXC الأربعة فشلت جميعاً بنفس register_conflict وspirv (1 لكل فئة/بديل). default الثلاثة نجحت في حزم Android، 6 ألوان و20 float وترتيبها محفوظة في كل منها، 1+1 modules وinterstage compatible؛ vertex inputs وfragment outputs وvertex resource shape exact. لكنها جميعاً تفشل تطابق vertex outputs وfragment inputs وfragment resource names/types، ولا يوجد بديل strict. source_tags_and_lod_exact وstate_exact false في الثلاثة: هذه flags الملاحظة وليست تحديداً نهائياً لاختلاف render state لأن مقارنة tuple/list قد تربكها. المدقق المستقل المثبت 6e90a0764a963465bc79a3ab8274aaa9ee1ee891 أعيد تشغيله في V8: 23 controls وactual MEASUREMENT_ONLY, admitted=7,built=3,exact_io_resource=0,strict_serialized_candidates=0. لا قبول runtime.
- المالك الفني WM اختار raw_default ويجري [47618177759/job145983021689](https://github.com/alwansan/raf/actions/runs/47618177759)، commit `731e65d933f027239abfb7fadc2e5e47e1548e1b` لسير العمل، 4 خطوات ناجحة وتجهيز المحرر عند المراجعة؛ لا تكرار. يختبر binding encoding وshared-sampler وsamplerless controls، ويقارن canonical JSON للوسوم والحالة. لا تفترض أن التطابق النوعي وحده يثبت ترتيب varying أو sampler mapping.
- [مقارن مستقل لتوقيعات الوحدات](qa/skybox_signature_drift.mjs)، commit `12bf40ac8a7ed72908ddb3e1cfd9d0a9e0a837fd` blob `3a2065472fd44fbf1d92a12d845cfdd91abd021d`، 16/16 ضوابط مؤلفة في V8، لا مدخلات أصلية. اختياري داخل scratch الخاص بالعامل: مرر JSON المتوقع من packet.modules وJSON الفعلي من sample.pass_modules (مرحلة 0/4 ووحدة واحدة لكل مرحلة):
  `node qa/skybox_signature_drift.mjs expected.json actual.json`
  يعيد أعداد التوافق عند Location ثابت، تساوي multiset أنواع IO دون ادعاء bijection، مقارنة موارد kind/name/type/array/multiplicity وkind/type/array فقط، تطابق descriptor set/binding لمفاتيح image/sampler فريدة مسماة، ويصنف الغياب أو التكرار ambiguous/unknown. لا ينشر أسماء/مواقع المصدر أو raw JSON. لا يشمل UBO أو sampled-pair graph أو الحالة الأصلية أو actual binding؛ يستكمل ولا يستبدل تشخيص العامل. يمكن تشغيل --self-test منفرداً. CI smoke الخاص بالمختبر 47618200801 queued عند المراجعة. لا بناء لعبة أو XAPK.


## فشل جزئي في المعايرة وتفصيل مراحل التحقق — 6 ديسمبر

- [47618177759/job145983021689](https://github.com/alwansan/raf/actions/runs/47618177759/job/145983021689) FAILURE على `731e65d933f027239abfb7fadc2e5e47e1548e1b`، 3 controls،14 خطوات ناجحة والتنظيف PASS. artifact15974705964 1015B SHA256 10c619df77857a27d46135d485b65c50d7712cd7df3dc8be0b17139ba1eee2c6 مطابق upload/API/run/head/branch، ZIP لم يفتح. أعيدت إثباتات البدائل السبعة، ونجح التحقق المستقل لقيم الخامة 6 ألوان و20 float بالترتيب الأصلي. ValueError في bundle_decode بعد المصدر، لم تنشر نتيجة تحدد أي arm/predicate أخفق. لا نتيجة معايرة graph أو state أو IO جديدة. لا تستنتج سببًا محددًا من هذه المرحلة العامة.
- مراجعة تصحيح العامل `9dba767d9977ddb4fc74fafa3eb5ce5ecc48c650`، blob `429be396732ff8e8a0259843740d272d5e4291c2`: مراحل ثابتة لكل arm، تحقق hash والـcontainer/schema/module/metadata/control، مواصلة الأذرع المستقلة بعد الخطأ وحفظ IO/state للمصدر قبل بوابة المعايرة، دون إسقاط شرط المعايرات الثلاث. [47619001106/job145985586371](https://github.com/alwansan/raf/actions/runs/47619001106) جارٍ، 4 خطوات PASS وتجهيز المحرر عند المراجعة. لا تكرار.
- [مدقق مستقل](qa/evidence/audit_wm01_skybox_binding_drift.mjs)، commit `64495215e5ae3725ba504c225c461c4d90217c6e` blob `d9bbdc8059eaa73167b24ec1f5a1e553a2691ef8`، 18/18 controls في V8، وتشغيل فعلي على إيصالَي 47618177759 = LEGACY_SOURCE_MATERIAL_ONLY، material_exact=true، graph_admitted=false. يتحقق من ترتيب الأذرع والمراحل وأعداد الموارد وعلاقات معايرة descriptor/shared/samplerless، وتناسق مجاميع graph وIO، ويفصل القياس الجزئي عن اكتمال القياس. لا يعيد بناء graph الخاص من مجاميع عامة. الاستخدام `node qa/evidence/audit_wm01_skybox_binding_drift.mjs stage.json observed.json` أو --self-test. لا اعتماد runtime ولا اختبار ARM64 أصلي.


## حالة الرسم متطابقة بعد canonical JSON؛ عائق samplerless محدد — 6 ديسمبر

- [47619001106/job145985586371](https://github.com/alwansan/raf/actions/runs/47619001106/job/145985586371) FAILURE، head `9dba767d9977ddb4fc74fafa3eb5ce5ecc48c650`، 4 controls و14 خطوة ناجحة والتنظيف PASS، artifact15973969455 1734B SHA256 feb94c1f4920b34b1c45b386f208458d49890271cd44af5c9f23549694522602 مطابق upload/API/run/head/branch، ZIP لم يفتح. الحزم الأربع built=true وshader_errors=0، exact addresses و1+1 modules لكل arm. الأصل 5 images/5 samplers و6 OpSampledImage constructions، صفر direct ops/unknown، ثلاثة metadata tables كل منها5 rows،26 saved values/order exact. كلا الطرفين7 varyings من نفس type multiset ولكن locations غير متطابقة وunique type-only bijection=false؛ interstage compatible، input/output الخارجيان 1/1 exact. canonical subshader/pass tags وLOD وpass type كلها exact، الفرق الوحيد في state هو gpuProgramID (معرّف مترجم، لا إثبات parity GPU). لا اختلافات state أخرى مُبلغ عنها.
- binding_control PASS (9 observations وtag08_set0_low8 للصورتين/العينات)، shared_control PASS (3/3 sentinel -1)، samplerless_control built/decode PASS ولكنه ValueError في control_calibration:3 images/2 samplers،3 OpSampledImage constructions بدلاً من 2 المتوقعة،1 direct op، zero unknown. ثلاث metadata tables لكل control كل منها3 rows. المدقق المستقل السابق 64495215... أعيد تشغيله على actual:18/18 controls، PARTIAL_CALIBRATION، completed_arms=3، source_bundle_admitted=true، source_interface_measured=true، graph_admitted=false. لا تسمية graph exact أو تخفيف معايرة.
- قراءة الكود المثبت: cal.sampled_pairs يعدّ كل OpSampledImage، بينما direct.image_accesses يسمح بـOpImage extraction من OpSampledImage. الفرضية القابلة للاختبار هي أن البناء الثالث يستهلكه OpImage ثم fetch، وليس موقع sampling ثالث. لا تثبتها الأعداد وحدها؛ افحص SPIR-V الخاص المصادق عليه. [مسبار مستقل](qa/spirv_sampled_image_consumers.mjs) commit `cdf8f3aa9fbb6012e1cb14bc3a7172f9fca79f84`، 12/12 controls مؤلفة في V8. يحصي static sampling/gather consumers وextraction/direct/query، ويُبقي الاستخدامات غير المصنفة معلقة؛ لا ينشر IDs أو names. شغّل `node qa/spirv_sampled_image_consumers.mjs /private/scratch/fragment.spv` مع spirv-tools على الأصل والضابط في scratch الخاص فقط. لا تعتمد العدد 3 وحده، ولا تحذف edge من graph دون إثبات مسار SSA واسم descriptor/metadata والـsentinel. [fixture مؤلف](qa/fixtures/sampled_image_consumers.spvasm) `f8a4d2c5b3038830c9bba465eacc7377a5f6ac59` و[CI](.github/workflows/sampled-image-consumer-controls.yml) `d308ae1cb5696e3267401603b05faee50b0517be` تم دفعهما للتحقق من fixture valid Vulkan، لم يظهر run بعد عند المراجعة. لا actual compiler module جديد فُحص في المختبر، لا تغيير WM أو GT أو XAPK.


## نجاح رسم الارتباط الاسمي للصور والعينات — 6 ديسمبر

- [47622302569/job145995898754](https://github.com/alwansan/raf/actions/runs/47622302569/job/145995898754) SUCCESS15 steps، head `059505e5719067746c6d6bc963db8dcff9cc66e8`،7 controls. artifact15976550800 2004B SHA256 4b2663e478a7d614ba0945260033cb9956609503ac749fbf12b3d2616e632973 مطابق upload/API/run/head/branch؛ ZIP لم يفتح. إيصال العامل blob b237e2dc5e3e25c0b0c55403e3491bb45285671a؛ stage وobservation مطابقان لسجل التشغيل الرسمي.
- ثبت lowering الحقيقي للضابط samplerless:3 assemblies،2 true samples،1 OpImage ثم fetch،0 unknown. ثلاثة metadata rows للـfetch missing، لكن transport sampler موجود؛ لا no-sampler sentinel calibrated (false/null). Shared sentinel -1 معاير مستقلاً، descriptor tag08_set0_low8 معاير. الأصل والمرشح 5 images/5 samplers/6 true sample operations/0 direct ops، 3/3 جداول metadata exact named image shapes، sampler metadata، sharing groups، multiplicity وdirect access. لا sentinel rows استُخدمت للمصدر. تطابق قيم الخامة26/26، tags وLOD/pass type exact، gpuProgramID وحده مختلف. بقيت مواقع7 varyings مختلفة مع type multiset exact ولا bijection وحيد بالنوع؛ لا دليل GPU runtime أو رسم السماء.
- [مدقق المختبر](qa/evidence/audit_wm01_skybox_binding_drift.mjs) تحديث `9d18f6634992135dff333c1a5be88b356497c593` blob efd105a640acb3ea1d908c5d1c9436fd95abab54. 18/18 legacy controls +16/16 consumer-aware actual-derived controls PASS؛ إيصال الفشل القديم PARTIAL_CALIBRATION؛ الجديد MEASUREMENT_ONLY، graph_admitted=true (3/3)، samplerless_sentinel_calibrated=false، runtime_verified=false. التشغيل node qa/evidence/audit_wm01_skybox_binding_drift.mjs --receipt receipt.json أو --consumer-controls receipt.json. لا يعيد بناء private graph من الأعداد. الخطوة التالية إثبات semantic mapping للـvaryings بالأدلة الثنائية الخاصة، مقارنة تنفيذ أصل/مرشح ضمن اختبار رسم معزول، ثم إثبات Skybox mode داخل Unity/Vulkan؛ لا قبول بالإنتاج بناءً على graph وحده. لا تعديل WM/GT أو XAPK.
