# ذاكرة المختبر البصري

30 نوفمبر 2026: نقطة البدء من بنية المختبر `0a6bb013d5c8948dd0e5fa205f95449352fbf388`؛ فحصه 46239750746 أثبت سبعة مسارات x86_64، ولم يثبت الإقلاع ARM64 الأصلي. قبل البدء كانت آخر نقطة GT المتحققة `114ec729e640c70335832d2f2a6db4e1977c29cd`، و[46500140577](https://github.com/alwansan/raf/actions/runs/46500140577) فحص Fire34 داخل Unity/Vulkan وليس APK على Android. لا يوجد بعد تشغيل APK بصري مثبت من هذا المختبر. لا تعتبر تعويض المصدر بقيمة ثابتة إصلاح إنتاج.

## Fire34 — بدء القياس
رأس البداية `2fb0341467dc626000db87363ebf772b7082c6da` مطابق للفرع قبل التغيير. لا مرشح ديناميكي مؤهل من 46500140577؛ الاختبار المؤلف موضح في [fire34/README.md](fire34/README.md). أُضيفت شيفرة APK DEX فقط، قياس A/B/A مرتين في GLES على x86_64، وضوابط مستقلة ولقطات ADB وقراءة GL؛ الحالة **تنفيذ CI مطلوب، لا نتيجة مثبتة بعد**. اقرأ أحدث Actions لنفس رأس الاختبار، ثم احفظ إيصال آمن بعد التحقق. لا تدّعِ Vulkan أو ARM64 أو إصلاح اللعبة. بعد النتيجة ناقش FFT/Foam ثم الخامات والمجسمات والأرض. لا تعديل للفرعين الآخرين.

### إيصال إطلاق CI (ليس إيصال نجاح)
رأس شيفرة الاختبار: `c51b711d033f15da68c66e9d579df99b61fddf55`. [Run 46502528819 / job 142144057303](https://github.com/alwansan/raf/actions/runs/46502528819/job/142144057303)، آخر حالة متحققة: in_progress؛ لا تعتمد أي نتيجة بكسلات أو APK hash قبل فحص المخرجات. أثناء العمل ظهر GT [46502019197](https://github.com/alwansan/raf/actions/runs/46502019197) ناجحاً على `5090feb0424b24da08b12b8454784a37e2c49d5c`؛ عنوانه ومراحل العمل تؤكد مقارنة حسابات UBO/constant على CPU Vulkan، بلا Player Android. لا يثبت بمجرده مرشح إصلاح إنتاج مؤهل. لا تُعاد جدولة الاختبار أو تُغلق بوابات GT من هذا الإيصال.

### نتيجة 46502528819 — فشل اللقطات مع نجاح GL
[إيصال آمن](fire34/receipts/46502528819.json). تحققت من ZIP وAPK SHA-256 الفعليين؛ ABI x86_64 للعملية والضيف، DEX دون native libs، Android 35 image rev9، emulator 37.3.10.0 وKVM، GLES SwiftShader فعلي. ست إطارات و48/48 قراءة RGBA مطابقة تماماً؛ لقطات ADB فشلت 2352/2352 ROI و196 ضابط تغير الهدف بسبب نافذة النظام Viewing full screen التي تحجب الهدف وتعتّم البقية 50%. لا PASS بصري. التصحيح محصور في إعداد واجهة ADB: إقرار نافذة التعليم عبر زرها الطبيعي عند إثبات هويتها، والتحقق من عدم تغير مرحلة A؛ لا تغيير للشيدر أو التسامحات. تشغيل جديد مطلوب للتحقق البصري الكامل. لا أصول لعبة أو Vulkan أو ARM64 أو استعادة إنتاج.

### Fire34 46504440884 — PASS للقياس الاصطناعي
[الإيصال](fire34/receipts/46504440884.json)، [الأثر](https://github.com/alwansan/raf/actions/runs/46504440884/artifacts/15419008804). تم تدقيق ZIP وAPK SHA-256؛ 48/48 GL و2352/2352 لقطة ROI مطابقة حرفياً، 6 إطارات، تكراران A/B/A، صفر خطأ. GLES SwiftShader، x86_64 للضيف وعملية DEX 64bit. انتهت بوابة القياس الاصطناعي للنار فقط، لا إصلاح Fire34 أو Vulkan أو هاتف.

### الماء/FFT/Foam — المرحلة التالية
[water/README.md](water/README.md): استعمل البنية الموروثة لاختبار Vulkan FFT 4x4 الفعلي على الضيف نفسه، واستخرج القراءة الفعلية normal/sentinel من نسخة instrumentation مؤقتة فقط؛ تحقق من المرجع العددي ثم انقل RGBA8 عبر CPU/ADB إلى APK GLES مرئي. A/B/A مرتين، صفحتا ماء دون/مع Foam، تأثير sentinel محصور في خانتين وعودة الضوابط. هذا ليس Vulkan presentation أو GPU interop أو محاكاة ماء RAFT، ولا توجد نتيجة قبل اكتمال CI. لا تعديل للفرعين المرجعيين.

### الماء 46506345324 — PASS للقياس الاصطناعي
[إيصال](water/receipts/46506345324.json)، [أثر](https://github.com/alwansan/raf/actions/runs/46506345324/artifacts/15419324590). تدقيق ZIP وAPK وPNG فعلي؛ Vulkan SwiftShader Subzero 1.3، RG32F/RG16F كل صيغة 16/16 first و16/16 second و16/16 sentinel، وفرق سلبي واحد مقصود. RG32F normal/sentinel من القراءة الفعلية، نقل CPU إلى RGBA8 ثم GLES. 6 إطارات/192 GL/9408 ROI ضمن التسامح، أقصى فرق قناة 1، 6860/9408 ROI حرفياً، تغير فقط الخانتان 6 و22، rollback مطابق. x86_64 native compute ELF، تطبيق DEX x86_64، لا interop أو Vulkan presentation أو استعادة ماء اللعبة.

### المجسمات/UV/الخامات/الأرض — المرحلة التالية
[mesh/README.md](mesh/README.md): ثمانية ألواح indexed VBO/EBO مؤلفة، A أبيض من ربط texture أبيض، B texture ملون، A رجوع، ثابتة هندسة/UV/shader/tint. ضوابط reference وU/V flip وtint وwhite tint وground repeat/single. فحص بصمات مدخلات upload مستقلة، 768 GL و37632 ROI عبر ست لقطات. اختبار GLES x86_64 فقط، النتيجة غير مثبتة إلى أن ينتهي CI. لا ادعاء سبب أو إصلاح RAFT الأصلي ولا تعديل للفرعين المرجعيين.

### المجسمات 46508034753 — PASS للقياس الاصطناعي
[إيصال آمن](receipts/mesh-46508034753.json)، [الأثر](https://github.com/alwansan/raf/actions/runs/46508034753/artifacts/15421198362). تحقق مستقل من ZIP/APK وPNG: 768/768 GL و37632/37632 ROI حرفياً، صفر فرق؛ 25600 بكسل متغير في الهدف لكل تكرار، الصور الكاملة A/rollback وإعادة التشغيل متطابقة. 5/5 بصمات مدخلات upload تطابق المرجع (ليست قراءة GPU bytes). GLES SwiftShader x86_64، لا استعادة مجسمات اللعبة. تكرر PASS للماء 46508034174 على رأس توثيق/mesh ولم يُدقق أثره مجدداً؛ الدليل الأساسي للماء 46506345324.

### الإضاءة والـNormal وفضاء الألوان والعمق
[lighting/README.md](lighting/README.md): اختبار مؤلف محدود لشدة الضوء 0/1/0، normal texture RGB مع اتجاه معاكس/flat، مقارنة code-space وsRGB صريح في الشيدر، depth test on/off حقيقي. ست إطارات، 192 GL و9408 ROI. ليس DXT5nm أو sRGB import/attachment أو shadow map أو استعادة اللعبة. بعد النجاح اجمع خط أساس مختبر القياس ولا توسع اصطناعياً بلا سؤال مفيد. GT [46507161980](https://github.com/alwansan/raf/actions/runs/46507161980) مرشح re-emission اجتاز البوابة الرقمية، ووفق الاستعادة الحية اختبار Unity A/B/A ما زال الخطوة التالية؛ ليس مرشح Android مؤهلاً بعد. لا تعديل للفرعين الآخرين.

### الإضاءة 46509870618 — PASS وخط الأساس مكتمل
[إيصال](receipts/lighting-46509870618.json)، [أثر](https://github.com/alwansan/raf/actions/runs/46509870618/artifacts/15423361062). ZIP/APK sha256 متحقق، 192/192 GL و9408/9408 ROI حرفياً؛ depth 24-bit؛ 12800 بكسل متغير في كل تكرار، الصور الكاملة rollback/relaunch متطابقة. لا DXT5nm أو shadow map أو sRGB import أو استعادة إنتاج. أعدت فحص الآثار الأربعة الخام معاً: 24 لقطة/1200 GL/58800 ROI ضمن الشروط، 1148/1200 و56252/58800 حرفياً، أقصى فرق 1، جميع rollback/relaunch مطابقة على الصور الكاملة. [التسليم](HANDOFF_AR.md) و[BASELINE.json](BASELINE.json). الحالة AUTHORED_BASELINE_COMPLETE؛ لا مرشح مؤهل. GT Unity [46508759433](https://github.com/alwansan/raf/actions/runs/46508759433) PASS execution / NO RECOVERY؛ المرشح الديناميكي لا يعالج alpha؛ census [46511132225](https://github.com/alwansan/raf/actions/runs/46511132225) in_progress عند التدقيق، بلا Player. القرار: لا CI أو مشاهد مؤلفة إضافية بلا سؤال محدد؛ عند الاستئناف تحقق من المرشح والمدخل المأذون أولاً. لا XAPK ولا هاتف ولا تغيير لبوابات GT أو الفرعين المرجعيين.
