# RAFT — تسليم أدلة الماء والسماء والظلال إلى GT ومختبر المرئيات
2 ديسمبر 2026 — qa/android-emulator فقط.

**الحالة: AUTHORED_GRAPHICS_BATCH_COMPLETE / ORIGINAL_RUNTIME_NOT_PROVEN.**

هذه مراجعة لأدلة GitHub Actions الموجودة وليست تشغيلًا جديدًا. البيئة Android API35 x86_64 على KVM، Vulkan Lavapipe (llvmpipe LLVM21.1.8، API1.3.0). رؤوس الاختبارات مثبتة أدناه؛ رأس التوثيق ليس رأس تنفيذ. تمت قراءة metadata وjob logs وartifact metadata لكل تشغيل رسومي من الثمانية والتحقق من terminal PASS/exit0 وadmission وhost/guest executable SHA المتطابقة. تمت إعادة مراجعة نتائج jobs لكل Smoke مرتبط وSmoke التصحيح. لم يُفك ZIP ولم تُعد قراءة البكسلات من الأرشيف، لذلك البصمات المعلنة ليست تحققًا مستقلًا من محتوى الأرشيف. الاحتفاظ بالآثار محدود؛ سجّل هذا الفهرس قبل انتهائه.

## مصفوفة الأدلة
| المسار / البوابة المعنية | التشغيل المثبت | قبول الصيغ | الحالات | ملاحظات البكسلات | Smoke المرتبط |
|---|---|---:|---:|---:|---:|
| shadow / G6 | [46839166894/job143315049866](https://github.com/alwansan/raf/actions/runs/46839166894/job/143315049866) | 2 | 14 | 224 | 7/7 |
| depth_copy / G4/G6 | [46841829913/job143324141185](https://github.com/alwansan/raf/actions/runs/46841829913/job/143324141185) | 2 | 20 | 320 | 7/7 |
| perspective / G4/G6 | [46843536523/job143329934706](https://github.com/alwansan/raf/actions/runs/46843536523/job/143329934706) | 2 | 14 | 224 | 7/7 |
| fft512 / G4 | [46845337232/job143336057579](https://github.com/alwansan/raf/actions/runs/46845337232/job/143336057579) | 4 | 16 | 4194304 | 7/7 |
| fft_phase / G4 | [46846932497/job143341493849](https://github.com/alwansan/raf/actions/runs/46846932497/job/143341493849) | 4 | 20 | 5242880 | 7/7 |
| fft_surface / G4 | [46848706948/job143347517400](https://github.com/alwansan/raf/actions/runs/46848706948/job/143347517400) | 4 | 20 | 5242880 | 6/7 |
| ambient_fog / G6 | [46851891419/job143358431140](https://github.com/alwansan/raf/actions/runs/46851891419/job/143358431140) | 2 | 16 | 768 | 7/7 |
| hdr_cube / G6 | [46853656362/job143364508820](https://github.com/alwansan/raf/actions/runs/46853656362/job/143364508820) | 2 | 14 | 672 | 7/7 |

المجموع: 8 تشغيلات رسومية، 22 قبول صيغة (قد تتكرر الصيغة)، 134 حالة، 14,682,272 ملاحظة بكسل/موضع عبر الحالات. العدد ليس بكسلات فريدة ولا إحصاء لموارد اللعبة. 18,874,368 عينة مركبة من FFT512/phase؛ 26,214,400 طلب عينة surface textureLod (ليس عدد texels الخام). 4,992 بايت قراءة خام عبر depth/ambient/HDR، و672 بايت مقارنة نسخ عمق ضمنها، لا تجمعهما. 1,048,768 ملاحظة استعادة bit-exact مصرح بها في terminal markers الخاصة بـsurface/ambient/HDR. لا جمع لهذه الوحدات المختلفة باعتبارها مقياس اكتمال.

## كيف يستخدم العميل GT هذا التسليم؟
- G1–G3 وG5: [BC backend handoff](BC_BACKEND_HANDOFF_AR.md) يغطي direct BC1/3 وarray/mips وfilter وsRGB وnormal/tangent وreflected transform وalpha. ابدأ بإثبات backend وraw/sampled الفرق؛ لا تستنتج فساد الموارد من SwiftShader.
- G4: FFT512 عبر RG/RGBA16F/32F على محاكي Lavapipe، مع صفوف وأعمدة فعلية وnegative controls، دليل قابل للاستفادة لتحديد نوع الفحص لا لحل Unity -102. يتطلب الأصل نفس-instance descriptor/image/layout/program identity والتشغيل المأذون. لا تستخدم layout مفترضًا أو shader تعويضًا.
- G6: depth/shadow وcopy وforward/reversed Z وambient/fog/HDR اختبارات معزولة مؤلفة. لا تدعي مطابقة PCF العتادي أو Skybox أو RenderSettings أو الشيدرات الأصلية. عند قراءة GT: level38 وlevel24 source-export مثبتان، و32 مشهدًا لاحقًا ضمن التخطيط؛ 199 Light source-export لا يعني rendered shadows. هذه معلومات قراءة فقط وفق RESTORE_AR.md عند الفحص.
- مختبر المرئيات يبقى مستقلًا؛ لا مرشح Android مؤهل ثبت في الاستعادة المقروءة. لا يُعاد اختبار مؤلف ناجح بلا سؤال سببي متميز، ولا تُطلب تجربة هاتف وسيطة. عند توفر مدخل مأذون، اربط نتيجة فعلية بهويته وABI/backend والشيدرات والموارد قبل إجراء مقارنة A/B.
- ARM64 الحقيقي مؤجل لتجربة المالك النهائية، لا يُعد ناجحًا ولا يمنع تقدم GT. لا XAPK من المختبر، لا تغيير إنتاج أو فروع أخرى، لا تجاوز حماية.

## فشل Smoke الذي يجب إبقاؤه
[46848706817/job143347517771](https://github.com/alwansan/raf/actions/runs/46848706817/job/143347517771) FAILURE (6/7 بعد اكتمال الفيديو). غاب سجل الإطار الأخضر عن مخرجات التحقق. لا دليل على سبب الغياب. [46850189918](https://github.com/alwansan/raf/actions/runs/46850189918) SUCCESS7/7 على رأس 2cee327d، 13/13 Bash controls في كل من ثلاثة jobs، وقراءات الأحمر/الأخضر/الأزرق في مساراتها المطلوبة. لا يُغير هذا تصنيف الفشل السابق أو يثبت أن اللقطة الناقصة تعافت فعلًا أثناء التنفيذ. أحدث Smoke46853656224 7/7.

## بيانات مثبتة قابلة للقراءة البرمجية
كتلة JSON أدناه مستخرجة من metadata والأسطر النهائية والتحقق من أعداد CASE في السجلات التي أُعيدت قراءتها، مع فصل artifact metadata عن التحقق من ZIP. للتحقق اللاحق: اقرأ run metadata بنفس run ID، وقارن head/branch/conclusion، ثم job logs لنفس job ID وterminal/job_pass/job_exit وhost/guest SHA؛ قارِن artifact ID والبصمة المعلنة. لا تعوض بيانات منتهية الاحتفاظ بنتيجة جديدة على HEAD مختلف.

```json
{
  "schema": "raft.emulator.graphics_receipt.v1",
  "date": "2026-12-02",
  "evidence_head": "12b98a5b5a37dc8166a49cbc47fa600814967d4f",
  "scope": "authored_android_x86_64_lavapipe_only",
  "game": false,
  "unity": false,
  "native_arm64": false,
  "artifact_archive_verified": false,
  "totals": {
    "runs": 8,
    "format_admissions": 22,
    "cases": 134,
    "pixel_observations": 14682272,
    "raw_bytes": 4992,
    "depth_copy_parity_bytes": 672,
    "fft_complex_image_samples": 18874368,
    "surface_sample_requests": 26214400,
    "restored_pixel_observations": 1048768
  },
  "records": [
    {
      "id": "shadow",
      "prefix": "VKS",
      "run": 46839166894,
      "job": 143315049866,
      "head": "f96c4d7fcfe4e27e843ec5c60deb9eb0b2578609",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "44d28254d63c0514a9ce21461c94ab0e6a45da92b3b81962ac122872f7f5bf8b",
      "guest_sha256": "44d28254d63c0514a9ce21461c94ab0e6a45da92b3b81962ac122872f7f5bf8b",
      "artifact": {
        "id": 15584940647,
        "reported_sha256": "ef30c6eaa2cf1102e227abb58a004774001d440f456f651d84e2d5ebe5c3f98a",
        "archive_verified": false
      },
      "smoke": {
        "run": 46839166693,
        "passed": 7,
        "total": 7
      },
      "terminal": "VKS_PASS formats=2 cases=14 pixels=224 depth_images=6 explicit_pcf=true",
      "job_pass": "VKS_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "VKS_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 2,
        "cases": 14,
        "pixels": 224,
        "depth_images": 6
      },
      "scope": "D16/D32; 6 rendered depth images; explicit PCF and comparison controls",
      "lane": "G6",
      "source": "qa/vk_shadow_probe.c"
    },
    {
      "id": "depth_copy",
      "prefix": "VDC",
      "run": 46841829913,
      "job": 143324141185,
      "head": "4a93869d07f6d9918ee147639ceeb137b5bb58b0",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "b08e04b87c71a9e8b3583da819cec213f0cd35c0746ed99dff7e8f8463ce267c",
      "guest_sha256": "b08e04b87c71a9e8b3583da819cec213f0cd35c0746ed99dff7e8f8463ce267c",
      "artifact": {
        "id": 15583349959,
        "reported_sha256": "5b533821309cd6a02b6b561d901aa12b5d1744b49bdbb4a69e7205b9252b9867",
        "archive_verified": false
      },
      "smoke": {
        "run": 46841829501,
        "passed": 7,
        "total": 7
      },
      "terminal": "VDC_PASS formats=2 cases=20 pixels=320 raw_bytes=960 parity_bytes=672 copies=18 independent=true",
      "job_pass": "VDC_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "VDC_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 2,
        "cases": 20,
        "pixels": 320,
        "raw_bytes": 960,
        "parity_bytes": 672,
        "copies": 18
      },
      "scope": "D16/D32; full/partial/decoy copy; independent destination and exact raw copy parity",
      "lane": "G4/G6",
      "source": "qa/vk_depth_copy_probe.c"
    },
    {
      "id": "perspective",
      "prefix": "VDL",
      "run": 46843536523,
      "job": 143329934706,
      "head": "e9d948b14e69b1ef2041a1d9d27cc05bafd3e264",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "8b685c109ec4536868e420c1e9cc180f174d0b34160079c65ae45f51fa2d531b",
      "guest_sha256": "8b685c109ec4536868e420c1e9cc180f174d0b34160079c65ae45f51fa2d531b",
      "artifact": {
        "id": 15585263028,
        "reported_sha256": "59d4a9413eebf08bcf8592fab302bd4a23c18d0d5421d1384a463b98e2dcf7be",
        "archive_verified": false
      },
      "smoke": {
        "run": 46843535883,
        "passed": 7,
        "total": 7
      },
      "terminal": "VDL_PASS formats=2 cases=14 pixels=224 depth_images=4 pairs=4 perspective=true",
      "job_pass": "VDL_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "VDL_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 2,
        "cases": 14,
        "pixels": 224,
        "depth_images": 4,
        "pairs": 4
      },
      "scope": "D16/D32; forward/reversed Z; perspective depth and authored foam; 64 paired observations",
      "lane": "G4/G6",
      "source": "qa/vk_depth_linear_probe.c"
    },
    {
      "id": "fft512",
      "prefix": "FFT512",
      "run": 46845337232,
      "job": 143336057579,
      "head": "f5585e0ef326893b0f339c3837c962de64b32ae3",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "3f5d8cef41373914e0862f37517a81b66a62feff4a1550a7f553d2749c0cf378",
      "guest_sha256": "3f5d8cef41373914e0862f37517a81b66a62feff4a1550a7f553d2749c0cf378",
      "artifact": {
        "id": 15587126886,
        "reported_sha256": "aae7f6c2642d308726a6811229ec4b0938440840d7a3bc2ab5e441263ff270ca",
        "archive_verified": false
      },
      "smoke": {
        "run": 46845337158,
        "passed": 7,
        "total": 7
      },
      "terminal": "FFT512_PASS formats=4 cases=16 size=512x512 pixels=4194304 paired_samples=8388608 inverse_unnormalized=true",
      "job_pass": "FFT512_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "FFT512_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 4,
        "cases": 16,
        "pixels": 4194304,
        "paired_samples": 8388608
      },
      "scope": "RG16F/RG32F/RGBA16F/RGBA32F; two storage FFT passes; sampled image; wrong binding/partial dispatch",
      "lane": "G4",
      "source": "qa/fft512_probe.c"
    },
    {
      "id": "fft_phase",
      "prefix": "FFTP",
      "run": 46846932497,
      "job": 143341493849,
      "head": "bfe71ae22d51478d04120adad702e90df9c5e9eb",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "2a22796f41a957cc626028dbe825f135a85f910820fc630011a7a7e2aca548f4",
      "guest_sha256": "2a22796f41a957cc626028dbe825f135a85f910820fc630011a7a7e2aca548f4",
      "artifact": {
        "id": 15586573049,
        "reported_sha256": "3cfd8ab88b34b15f528a2677a74ee4dd6ca1469707184e05b57401e5a98588d0",
        "archive_verified": false
      },
      "smoke": {
        "run": 46846932281,
        "passed": 7,
        "total": 7
      },
      "terminal": "FFTP_PASS formats=4 cases=20 size=512x512 pixels=5242880 paired_samples=10485760 nonquarter=true reused_images=true",
      "job_pass": "FFTP_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "FFTP_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 4,
        "cases": 20,
        "pixels": 5242880,
        "paired_samples": 10485760
      },
      "scope": "Four formats; changing sparse spectrum; non-quarter phases; stale frame and wrong direction",
      "lane": "G4",
      "source": "qa/fft512_phase_probe.c"
    },
    {
      "id": "fft_surface",
      "prefix": "FFTS",
      "run": 46848706948,
      "job": 143347517400,
      "head": "45318e295f3923553b9c1304bae23706c774efe4",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "5fb2b3ec9949fb25a3cc96d94b77a53dbddc1323bc9bfb613f0bf7bd659a35f0",
      "guest_sha256": "5fb2b3ec9949fb25a3cc96d94b77a53dbddc1323bc9bfb613f0bf7bd659a35f0",
      "artifact": {
        "id": 15587383059,
        "reported_sha256": "ebcbbd5fc9d06d096f56645219490506f2c54d2d4f7e0e6813b5bb3e61b1c9f5",
        "archive_verified": false
      },
      "smoke": {
        "run": 46848706817,
        "passed": 6,
        "total": 7
      },
      "terminal": "FFTS_PASS formats=4 cases=20 size=512x512 pixels=5242880 filtered_taps=26214400 restored_pixels=1048576 producer_reused=true",
      "job_pass": "FFTS_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "FFTS_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 4,
        "cases": 20,
        "pixels": 5242880,
        "filtered_taps": 26214400,
        "restored_pixels": 1048576
      },
      "scope": "Exact phase producer reused; repeat/clamp/nearest and swapped slopes; authored curvature foam",
      "lane": "G4",
      "source": "qa/fft512_surface_probe.c"
    },
    {
      "id": "ambient_fog",
      "prefix": "VAF",
      "run": 46851891419,
      "job": 143358431140,
      "head": "c7e9acc50163c368c75b8d34611d657428c24cfe",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "5e17b61de32e11da539623450a318726ed4d425fdb67e16ea349625e34ccfd6b",
      "guest_sha256": "5e17b61de32e11da539623450a318726ed4d425fdb67e16ea349625e34ccfd6b",
      "artifact": {
        "id": 15588917659,
        "reported_sha256": "3cff7fbd696b8cd9842f9ca8ba31bcf3946c2671e0d3acf8ec7c9b7189552b90",
        "archive_verified": false
      },
      "smoke": {
        "run": 46851891341,
        "passed": 7,
        "total": 7
      },
      "terminal": "VAF_PASS formats=2 faces=6 mips=3 uploads=36 raw_bytes=1008 cases=16 pixels=768 restored=96",
      "job_pass": "VAF_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "VAF_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 2,
        "faces": 6,
        "mips": 3,
        "uploads": 36,
        "raw_bytes": 1008,
        "cases": 16,
        "pixels": 768,
        "restored": 96
      },
      "scope": "RGBA8 UNORM/SRGB; cube faces/mips, ambient/reflection and linear/exponential fog",
      "lane": "G6",
      "source": "qa/vk_ambient_fog_probe.c"
    },
    {
      "id": "hdr_cube",
      "prefix": "VHC",
      "run": 46853656362,
      "job": 143364508820,
      "head": "12b98a5b5a37dc8166a49cbc47fa600814967d4f",
      "branch": "qa/android-emulator",
      "status": "success",
      "backend": "llvmpipe (LLVM 21.1.8, 256 bits)",
      "api": "1.3.0",
      "host_sha256": "33d1f229da3362aa8a90532d79b9e63cebb0ad7cbd466e3471f13c2659f8d7e9",
      "guest_sha256": "33d1f229da3362aa8a90532d79b9e63cebb0ad7cbd466e3471f13c2659f8d7e9",
      "artifact": {
        "id": 15590570930,
        "reported_sha256": "458d0b95b3fbc4e9bd7ab8c0de9ecc4756d285e4f8626c4eb1bde13a8dec8b24",
        "archive_verified": false
      },
      "smoke": {
        "run": 46853656224,
        "passed": 7,
        "total": 7
      },
      "terminal": "VHC_PASS formats=2 faces=6 mips=3 uploads=36 raw_bytes=3024 cases=14 pixels=672 hdr=672 restored=96",
      "job_pass": "VHC_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false",
      "job_exit": "VHC_JOB_EXIT phase=passed rc=0",
      "counts": {
        "formats": 2,
        "faces": 6,
        "mips": 3,
        "uploads": 36,
        "raw_bytes": 3024,
        "cases": 14,
        "pixels": 672,
        "hdr": 672,
        "restored": 96
      },
      "scope": "RGBA16F/RGBA32F; within-face texels, rotation, mip blend, exposure and HDR preservation",
      "lane": "G6",
      "source": "qa/vk_hdr_cube_probe.c"
    }
  ],
  "smoke_recovery": {
    "failed_run": 46848706817,
    "failed_job": 143347517771,
    "failed_reason": "green frame marker absent from printed verification output; root cause unknown",
    "recovery_run": 46850189918,
    "recovery_head": "2cee327df6bd7a7a01b4d85ba9f9522f6b0798bd",
    "passed": 7,
    "total": 7,
    "bash_controls_per_job": 13,
    "verified_jobs": [
      143352600149,
      143352600712,
      143352600865
    ]
  }
}
```

## قرار المرحلة التالية
أغلق تكرار دفعة الاختبارات المؤلفة الحالية. الأولوية لأي سؤال سببي لم يُختبر بعد ويرتبط بدليل جديد من GT (مثلاً view-relative mip/layer selection أو مرشح فعلي مأذون)، لا زيادة عدد البكسلات لنفس الفرضية. لا تعتمد استعادة اللعبة على هذا المختبر ولا تنتظر نتيجة هاتف قبل اكتمال العمل.


## PostFX temporal exposure — تسليم إضافي مثبت 2 ديسمبر 2026

[POSTFX_HANDOFF_AR.md](POSTFX_HANDOFF_AR.md) يجمع سلسلة HDR Bloom والتعريض الزمني وRGBA32F/8-bit output، ويثبت حدود الأدلة: 10 تشغيلات ناجحة مؤلفة، واختبارات مقارنة binary-identical على محركين، ليست إصلاح الأصل أو عرض الشاشة. مسار G6 ReflectionProbe الأصلي ما زال مسؤولية GT؛ اقرأ دليل المصدر 46878637354، لا تفترض حقولًا أو texture providers. المختبر يضيف اختبارًا مستقلًا للـbox projection فقط، بلا اعتماد إلزامي أو تغيير GT.
