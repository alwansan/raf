# تسليم مختبر المحاكي — ضغط الـNormal Map الأصلي

6 ديسمبر 2026. هذا تسليم للعمّال المخوّلين بقراءة الأصل، وليس تصريحاً للمختبر بجلب بيانات اللعبة. لا تعدّل فرع GT أو WM من المختبر، ولا تنشر المخرجات الخاصة.

## الأدلة التي يُبنى عليها

- [47606878795](https://github.com/alwansan/raf/actions/runs/47606878795): weighted exhaustive ASTC4x4، عينة اصطناعية، 1280/1280 وعينتا الترميز المتقابلتان، دون أخطاء نقل. تحسن حاصل R*A في 357 من 640 عينة وتراجع في 205، وتطابق 78. ليس اختيار إنتاج.
- [47592442469](https://github.com/alwansan/raf/actions/runs/47592442469) و[47595890498](https://github.com/alwansan/raf/actions/runs/47595890498): العامل WM أثبت 41 مستوى Mip لأربعة Normal Maps، 3,233,108 texels، تطابق حاصل R*A وG بين packed/native على مستوى texel، وتباين فعلي في ETC1. لا تُستنتج منه مساواة الترشيح دون اختبارها.
- [47608576565](https://github.com/alwansan/raf/actions/runs/47608576565): 6/6 اختبارات أداة الترشيح مستقلة عن الأصل ناجحة.

## الواجهة الخاصة

الملفات الثلاثة المترابطة مثبتة في هذا الفرع:
- `qa/astc_encoder_quality.py` blob `98ae12b13d888f364cef87918a5272d34f7335f4`
- `qa/normal_filter_source_contract.py` blob `c6f5eb6b2b526f5d6ab63f73549f1d947d1263e8`
- `qa/normal_astc_private_bridge.py` blob `993989633d30b07cbf59829d1b85b4f673a833da`

يأخذ الجسر سلسلتين RGBA8 متصلتين (من دون أي رأس أو حشو، مستويات Mip الأصلية بالترتيب من الأكبر للأصغر) من عملية مصرح بها مثل `wm01_native_normal_chain.payloads` بعد تحقق العامل من هوية المصدر والبايتات وعدادات كل mip. مثال شكل ملف manifest محلي، أسماء اصطناعية فقط:

```json
{
  "schema": "RAFT_PRIVATE_NORMAL_CHAIN_V1",
  "width": 1024,
  "height": 1024,
  "mips": 11,
  "packed": {"file": "packed.rgba", "sha256": "<actual_private_sha256>"},
  "native": {"file": "native.rgba", "sha256": "<actual_private_sha256>"}
}
```

تثبيت astcenc وlibastcenc5d بنسخة 4.7.0+ds-2build3 من Ubuntu Noble، والتحقق من بصمة astcenc المثبتة في الكود. Python 3.12 وtexture2ddecoder==1.0.6 من wheel x86_64 المثبت ببصمة `09b98ea4d66e21aca42558727dc609a8a952e2b6eb09d0ee8e0e52ba14b7848a`. تحقق من blobs قبل الاستخدام. استخدم البيئة الخاصة المعتمدة ولا تطبع manifest أو المسارات أو hashes الخاصة.

```bash
python3 qa/normal_astc_private_bridge.py /private/scratch/manifest.json /usr/bin/astcenc
```

الجسر يفرض السلسلة الكاملة وهويات الملفات المحلية، ويقارن 4 مرشحين: packed/native × thorough/weighted exhaustive، ASTC4x4 LDR، كل mip مستقلة، لا إعادة تحجيم أو توليد mip. يقيس المرشح نسبة إلى packed الأصلي؛ يقيس native أيضاً كمرجع منفصل، ويشترط أولاً تطابق حاصل R*A وG لكل texel مع native. مقياس الترشيح يقيّم 64 نقطة لكل mip صحيح و3*64 نقاط للـLOD الكسري بين كل مستويين، مع clamp-to-edge؛ 4 سلاسل / 41 mip تعني 9,728 عينة لكل مرشح على هذه الشبكة، لا جميع نقاط UV. يحسب raw product/green وأخطاء العينات والمقاييس الزاوية وفق نموذج افتراضي معلن، وليس دليلاً على shader decode أو sampler الحقيقي. حجم ASTC4x4 النظري للدفعة 3,233,216 بايت مقابل 12,932,432 RGBA8 (لا قياس للذاكرة). لا يخزن المرشح النهائي ولا يصدر أصولاً؛ يعيد فقط aggregate آمن ويزيل scratch. وضع self-test لا يستدعي الأصل. [47609356053](https://github.com/alwansan/raf/actions/runs/47609356053) ناجح؛ تم إثبات تثبيت النسخ المحددة ومرور جميع بوابات التكامل والاختبارات السلبية في سجل job145955226510. لم تُختبر الأصول الأصلية في هذا التشغيل.

## بوابات تالية

البيانات المرجعية للدفعة معروفة للـWM، فلا تُكرر اختبارات الاصطناعي ولا تدخل البيانات إلى هذا الفرع. عند نجاح الجسر، يختار العامل مرشحاً بناء على نتائج المصدر، ويثبت ترميز كل mip مستقل، هوية المصدر، sampler الأصل الفعلي، ثم يختبر المرشح على نفس المشهد/المادة/الشيدر والقناة الأصلية بتجربة A/B/A. لا يلزم أن يكون أي ترميز أفضل من الآخر لكل العينات. لا يتم اعتماد أي إنتاج أو XAPK أو استنتاج توافق GPU الهاتف من هذه الخطوة.

## فحص حدود UV وفق sampler المصدر

أضيف [normal_edge_filter_contract.py](qa/normal_edge_filter_contract.py) blob `ada2c870dcc0c403ceaa900d31f6fc14db835a42`، commit `5886e7ec1133baf574a4cb38f893f4c479bae53e`. يقبل سلسلة packed/native/candidate المفكوكة مسبقاً عبر manifest محلي RAFT_NORMAL_FILTER_INPUT_V1 (المستويات والملفات والبصمات وفق `normal_filter_source_contract.py`) وملف JSON خاص يتضمن حقول sampler الستة كما يعيدها `source_sampler` في WM: filter_mode, aniso, mip_bias_bits, wrap_u, wrap_v, wrap_w. يجب أن تكون القيم موثقة لدى العامل لا مفترضة. يدعم point / bilinear-nearest-mip / trilinear وRepeat / Clamp / Mirror لكل محور. يرفض القيم الأخرى بما فيها MirrorOnce دون تخمين. ينفذ 132 إحداثية حافة/زاوية لكل LOD على شبكة Q16، تشمل قبل وبعد 0 و1 بربع texel تقريباً. يختبر LOD الكسري 0.25/0.75 للجميع ويضيف 0.5 للـtrilinear فقط لتجنب تعادل nearest-mip. يفصل مقاييس R*A وG لكل محور وزاوية ومستوى، ولا يطبع محتوى العينات أو hashes الخاصة. لا يحاكي anisotropy أو mip bias أو implicit derivatives ولا يثبت sampler الفعلي أو GPU أو shader. يمكن استدعاء compare مباشرة في مرحلة فك الضغط الخاصة لتجنب إعادة الترميز.

```bash
python3 qa/normal_edge_filter_contract.py /private/scratch/mip-manifest.json /private/scratch/sampler.json
```

[47610133719](https://github.com/alwansan/raf/actions/runs/47610133719): نجحت الاختبارات الستة (job145957677302، 5 خطوات ناجحة)، وأصبحت الأداة جاهزة لاستخدام العامل في البيئة الخاصة. لا مصدر خاص في المختبر.


## دمج المقارنة الداخلية والحواف في مرور ترميز واحد

النسخة الجديدة من `qa/normal_astc_private_bridge.py` عند [affb9e1deeb946e6d9b7f81ac89d5e6b7fafa2a3](https://github.com/alwansan/raf/commit/affb9e1deeb946e6d9b7f81ac89d5e6b7fafa2a3)، blob `014bf42db057f685c95632b72fed82b458ec6309`. احتفظ بالنسخة السابقة المثبتة أعلاه كمرجع تاريخي. تستورد النسخة الجديدة oracle الحواف المثبت أعلاه. عند تمرير sampler المصدر الخاص، يُحسب القياس الداخلي clamp التشخيصي وقياس الحواف على نفس مخرجات فك ضغط كل مرشح، بلا إعادة ترميز إضافية:

```bash
python3 qa/normal_astc_private_bridge.py /private/scratch/manifest.json /usr/bin/astcenc /private/scratch/sampler.json
```

ناتج RAFT_PRIVATE_NORMAL_CHAIN_COMPARISON_V2 يفصل النتائج الداخلية عن نموذج الحواف وفق sampler المُدخل. يضم 37 هدفاً مستقلاً للمقارنة Pareto (raw product/G وthresholds، interior product/G، edge product/G لكل نطاق all/U/V/corner)، دون جمع وحدات مختلفة أو أوزان اعتباطية. المرشح غير المهيمن عليه ليس اختيار إنتاج؛ يمكن وجود عدة مرشحين متعارضين أو متساويين. الأعداد الكبيرة في Q16 exact integers؛ اقرأ JSON في Python أو محلل يحفظ دقة الأعداد الصحيحة، لا JavaScript Number لحقول المقاييس الكبيرة. لا يثبت anisotropy أو mip bias أو implicit LOD أو shader أو GPU أو المصدر. لا ينشر bytes أو hashes خاصة. إذا لم يمر sampler، يبقى ناتج V1 دون edge أو Pareto. [اختبار الدمج 47611761720](https://github.com/alwansan/raf/actions/runs/47611761720) ناجح (job145962810151، خمس خطوات ناجحة وNORMAL_ASTC_BRIDGE_CONTROLS_PASS)، بما في ذلك اختبار الدمج ومقارنة Pareto. لا نتيجة من الأصول الأصلية بعد. لا يُطلب نقل الأصول إلى المختبر.

اختبار Vulkan للحواف [47610952343](https://github.com/alwansan/raf/actions/runs/47610952343) نجح على العينة الاصطناعية المثبتة، 6144/6144 ضمن حد التحقق،1024/1024 rollback bit-exact، max GPU-vs-decoded 1/255، أربعة أذرع exact raw transport. التطابق الحسابي للـRGBA8 في R*A/G بين packed/swapped ثابت في 1536/1536 مقارنات؛ ASTC weighted ليس مكافئاً على كل عينة (1440/1536 اختلاف حاصل الضرب). هذا اختبار فعلي لمجموعة UV وحدود وأوضاع wrap محددة في Lavapipe، ليس اختباراً للأصول الأصلية أو الهاتف.


## تدقيق الدفعة الأولى (أربع سلاسل) دون إعادة الترميز

[normal_astc_batch_gate.py](qa/normal_astc_batch_gate.py) blob `703ea77be5c79c115225d60ad289474c1a511784`، commit `10f1e7fc859a1ef745edeee0d9b2f37e2038e167`. بعد استخراج JSON الآمن لكل حالة من ناتج V2، شغّل محلياً:

```bash
python3 qa/normal_astc_batch_gate.py case0.json case1.json case2.json case3.json
```

يطابق أبعاد الحالات الأربع و41 mip و3,233,108 texels و12,932,432 RGBA8 bytes و3,233,216 ASTC4x4 bytes لكل مرشح؛ 9,728 عينة داخلية لكل مرشح عبر الدفعة. عدد عينات الحواف يعتمد على filter_mode الموثق لكل حالة. يتحقق من جمع أعداد العينات والخطأ ومقاييس الحدود ومجاميع/max لكل mip ولكل نوع حافة، ومن Pareto عبر37 هدفاً. لا يمكن إعادة حساب p95 المجمعة من p95 الجزئية وحدها، لذا يفحص اتساق نطاقها وعدد القيم غير الصفرية فقط، وليس صحة توزيعها الفعلي. لا يقرأ أي texture أو يعيد الضغط أو يختبر GPU. لا يثبت هوية الحالات: case0 وcase2 لهما أبعاد متطابقة، لذا يجب أن يثبت العامل تعيين كل تقرير إلى مورد المصدر المعتمد قبل الاستدعاء. لا يُقبل التقرير كدليل على صحة الشيدر أو اللعبة. [اختبار البوابة 47612616756](https://github.com/alwansan/raf/actions/runs/47612616756) ناجح (job145965482336، ستة اختبارات وخمس خطوات وNORMAL_ASTC_BATCH_GATE_CONTROLS_PASS). الاختبارات مؤلفة للتحقق من اتساق التقارير؛ لم تُقرأ أصول اللعبة أو تُرمّز في هذا التشغيل.
