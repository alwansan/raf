# مقارنة اتجاه انعكاس السماء مع التكستشر الأصلي — 6 ديسمبر 2026

[المقارن](qa/cube_orientation_compare.py) commit `70908f41d6d2e348ef0a8e5dfb0e0e5502ae94dc` blob `2f13fb66f6d295ed59cc26aeefc315db355799e8`؛ [CI](https://github.com/alwansan/raf/actions/runs/47615065507).

هذه أداة تشخيص خاصة بالعامل المخوّل بعد تشغيل شيدر السماء وقراءة الـCubemap الناتج. لا تُنقل بيانات الأصل إلى المختبر. يجب أن يثبت العامل هوية الأصل وفك BC6H لكل تفسير وترتيب الميبات، وهوية readback من Unity، وتطابق الأبعاد والـmip chain والإحداثيات الخطية؛ الأداة تتحقق من الملفات المحلية وأطوالها وSHA256 فقط، ولا تثبت provenance. لا تخفض الدقة أو تغيّر exposure أو تولّد mip للتوفيق بين بيانات غير متطابقة.

مثال manifest محلي (استبدل قيم SHA256 بالتجزئات الفعلية):
```json
{
  "schema": "RAFT_CUBE_ORIENTATION_INPUT_V1",
  "width": 128,
  "mips": 8,
  "reference": {
    "file": "generated.rgba32f",
    "sha256": "<actual SHA256>",
    "format": "rgba32f",
    "order": "face_major"
  },
  "candidates": [
    {
      "label": "bc6h_unsigned_face_major",
      "payload": {
        "file": "decoded.rgba16f",
        "sha256": "<actual SHA256>",
        "format": "rgba16f",
        "order": "face_major"
      }
    }
  ]
}
```

```bash
python3 qa/cube_orientation_compare.py /private/scratch/cube-manifest.json
```

يمكن إضافة المرشحين `bc6h_unsigned_mip_major` و`bc6h_signed_face_major` و`bc6h_signed_mip_major` و`generated_rollback`، بأسماء ثابتة لا تكشف هوية المورد. قيمة order تصف ترتيب **الملف المفكوك الفعلي** بعد المعالجة، ولا تعني تلقائياً ترتيب BC6H الأصلي. جميع الملفات raw RGBA binary16 أو binary32 little-endian، صفوف كاملة حسب ترتيب الوجه + mip المحدد، دون padding أو headers. الوجه المرجعي القياسي +X,-X,+Y,-Y,+Z,-Z؛ العامل مسؤول عن تهيئة ترتيب readback إلى هذا الاصطلاح أو توثيق الاختلاف. الحقول غير المنتهية تُرفض، ولا تُصفّر. RGB يقارن بقيم exact integer بوحدة 2^-149 (الأخطاء decimal strings)، وalpha يسجل عدد قيم 1 منفصلاً.

المقارنة تفحص 24 دوراناً و24 انعكاساً إحداثياً عاماً؛ كل transform يطبق signed permutation للاتجاه المرجعي إلى اتجاه المرشح عبر **جميع** الوجوه والميبات. مقياس الاختيار التشخيصي مجموع الفروق المطلقة RGB، وليس مسافة إدراكية. شبكة متناظرة تصل إلى16x16 لكل وجه/mip، ثم full-grid للمرشح الفريد الأفضل في الشبكة فقط. تظل التعادلات معروضة ولا تُكسر اعتباطياً؛ تسجل كذلك أفضل الدورانات وحدها وأفضل الانعكاسات وحدها، وأفضل كل mip. لا يثبت أفضل توافق أن ترتيب الأصل صحيح، ولا يجرب كل تبديل وجوه عشوائي أو تحوير منفصل لكل وجه. إعادة توليد الانعكاس قد تغير الإضاءة والترشيح وشدة HDR، لذا لا تعني أقل قيمة خطأ equivalence. لا نتيجة أصلية قبل تشغيل العامل.

اختبار BC6H الاصطناعي [47614251535](https://github.com/alwansan/raf/actions/runs/47614251535) فعلي ناجح: 18 mode11 blocks، 864 مكوناً مطابقاً لمرجع bcdec، 480 عينات Vulkan، 240/240 parity مع RGBAHalf و96/96 rollback. هذه المقارنة للحواف الثابتة لا تثبت كل أوضاع الضغط أو ترتيب المصدر أو محرك Skybox.

نجحت اختبارات الأداة الستة في [47615065507/job145973216074](https://github.com/alwansan/raf/actions/runs/47615065507/job/145973216074)، خمس خطوات ناجحة وCUBE_ORIENTATION_CONTROLS_PASS. لا يوجد اختبار على الأصل بعد.
