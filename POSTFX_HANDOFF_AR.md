# RAFT — تسليم PostFX / HDR والتعريض الزمني

2 ديسمبر 2026؛ فرع qa/android-emulator فقط. **AUTHORED_POSTFX_COMPLETE / ORIGINAL_RUNTIME_NOT_PROVEN.**

فهرس من سجلات README والأدلة السابقة؛ تمت إعادة مقارنة سجلي التشغيل الأخيرين مباشرة في هذه الدورة. لا إعادة تشغيل للدفعة، ولا فتح ZIP مستقل. لا تجمع الأعداد المتداخلة باعتبارها موارد أو بكسلات فريدة.

| المرحلة | التشغيل | Backend | أهم القياس |
|---|---|---|---|
| Bloom compute | [46862090322/job143393732428](https://github.com/alwansan/raf/actions/runs/46862090322/job/143393732428) | Lavapipe | 12 حالات/3072 vec4 |
| Bloom raster | [46865205439/job143404637094](https://github.com/alwansan/raf/actions/runs/46865205439/job/143404637094) | Lavapipe | 28 حالة/1792 بكسل |
| Histogram temporal | [46867351190/job143412109292](https://github.com/alwansan/raf/actions/runs/46867351190/job/143412109292) | SwiftShader | 18 إطار/1152 bins |
| Histogram comparator | [46868615620/job143416521446](https://github.com/alwansan/raf/actions/runs/46868615620/job/143416521446) | Lavapipe | 25/25 سطر مطابق |
| Separate submissions | [46870571802/job143423328290](https://github.com/alwansan/raf/actions/runs/46870571802/job/143423328290) | Lavapipe | 18 fenced submissions/25 سطر مطابق |
| GPU tone consumer | [46871950511/job143428128838](https://github.com/alwansan/raf/actions/runs/46871950511/job/143428128838) | Lavapipe | 432 vec4/280 controls |
| Float raster | [46875361639/job143439994975](https://github.com/alwansan/raf/actions/runs/46875361639/job/143439994975) | Lavapipe | 432 بكسل/280 controls |
| Float raster comparator | [46876790585/job143444983006](https://github.com/alwansan/raf/actions/runs/46876790585/job/143444983006) | SwiftShader | 46/46 سطر مطابق |
| 8-bit color | [46878614989/job143451357838](https://github.com/alwansan/raf/actions/runs/46878614989/job/143451357838) | SwiftShader | 1728 بكسل/864 controls |
| 8-bit comparator | [46880116247/job143456598453](https://github.com/alwansan/raf/actions/runs/46880116247/job/143456598453) | Lavapipe | 49/49 سطر مطابق |

- نفس executable في أزواج histogram وfloat raster و8-bit color. توافق 25/46/49 سجلًا على المحركين ليس raw float/byte parity. في 8-bit: 18 fenced frames،72 draws،4 targets،1728 pixel observations،864/864 gamma controls،max_error1 من255،Alpha/parity/guards/restoration_bad0،1216 restored bytes. كل هذه النتائج مؤلفة مع offscreen readback؛ لا display presentation أو Unity أو RAFT الأصلي.
- [46863781512](https://github.com/alwansan/raf/actions/runs/46863781512/job/143399644276) فشل compile مستقل قبل تشغيل Bloom raster؛ عولج في46865205439. [46871950550](https://github.com/alwansan/raf/actions/runs/46871950550/job/143428129623) Smoke FAILURE6/7 قبل Split، بقي الفشل موثقًا؛ bounded capture tests 6/6 في كل من سبعة jobs وSmoke46873599294 7/7، جميع actual captures من المحاولة الأولى، السبب السابق غير مثبت. أحدث Smoke46880116112 7/7.
- الاستخدام الاختياري لـGT: تحقق من هوية برنامج PostFX الأصلي والـpass/variant والـRenderTexture format وsRGB/linear state والـdescriptor/readback قبل تطبيق نفس نمط الضوابط. لا تعتمد معادلة Reinhard المؤلفة كبديل عن شيدر اللعبة ولا تغلق G4/G6. عند توفر مدخل مأذون اربط الأدلة بهويته. Native ARM64 مؤجل لاختبار المالك النهائي؛ لا XAPK أو تغيير فروع أخرى.

## فهرس البصمات
```json
[
  {
    "name": "Bloom compute",
    "run": 46862090322,
    "job": 143393732428,
    "head": "76e3260010f645828d4ec0f21312efc1468599be",
    "backend": "Lavapipe",
    "observations": "12 حالات/3072 vec4",
    "host_sha256": "5826cfdaca11dfb871c5097c12004376f7a04a5ce2c6cc69128047f8b7cf3796",
    "guest_sha256": "5826cfdaca11dfb871c5097c12004376f7a04a5ce2c6cc69128047f8b7cf3796",
    "artifact": {
      "id": 15594400964,
      "reported_sha256": "542388d4efe1563b53067b4bdc84929f86b517ec19ded1fb3c3e0bf2a778a6cc",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Bloom raster",
    "run": 46865205439,
    "job": 143404637094,
    "head": "4160c747426cdebc1f96598d00cf2926c5a9f9d0",
    "backend": "Lavapipe",
    "observations": "28 حالة/1792 بكسل",
    "host_sha256": "2bd277e7710d41b25f916fd815470813dc307cbcef4bb6de48e1035e02ccf10b",
    "guest_sha256": "2bd277e7710d41b25f916fd815470813dc307cbcef4bb6de48e1035e02ccf10b",
    "artifact": {
      "id": 15595269456,
      "reported_sha256": "4f40c86a64853ef0fa6a0a9161d98df647ef776c0ae2bee1ec46cb381f772db3",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Histogram temporal",
    "run": 46867351190,
    "job": 143412109292,
    "head": "9a8ec76a4b42626bbc66c5450866cc42029fe04e",
    "backend": "SwiftShader",
    "observations": "18 إطار/1152 bins",
    "host_sha256": "5789d28f031790f798c722ca4691fe5162a6f65e053e4ec59a69898c6b12adf2",
    "guest_sha256": "5789d28f031790f798c722ca4691fe5162a6f65e053e4ec59a69898c6b12adf2",
    "artifact": {
      "id": 15594519746,
      "reported_sha256": "c7e213ae50afdf1c84594d2ff7837640c14d1510a2352ed04cb56dbd6f2b5595",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Histogram comparator",
    "run": 46868615620,
    "job": 143416521446,
    "head": "9af8c0a51594e4ca9943ebd044d95e7678c34eb6",
    "backend": "Lavapipe",
    "observations": "25/25 سطر مطابق",
    "host_sha256": "5789d28f031790f798c722ca4691fe5162a6f65e053e4ec59a69898c6b12adf2",
    "guest_sha256": "5789d28f031790f798c722ca4691fe5162a6f65e053e4ec59a69898c6b12adf2",
    "artifact": {
      "id": 15597411073,
      "reported_sha256": "d4f87b642b7bd94481a9a7c3c6a9e916e79485805540fcde4a8be6425e39ce2d",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Separate submissions",
    "run": 46870571802,
    "job": 143423328290,
    "head": "f7f8363331068e73fd749fa2f43f01ed9a1db4f6",
    "backend": "Lavapipe",
    "observations": "18 fenced submissions/25 سطر مطابق",
    "host_sha256": "a6b7a38285ff9a9f827fe9427149f2ed3a135501732c1aa70a11ab1312cf45d0",
    "guest_sha256": "a6b7a38285ff9a9f827fe9427149f2ed3a135501732c1aa70a11ab1312cf45d0",
    "artifact": {
      "id": 15598054272,
      "reported_sha256": "758c5a3ad69244fef2aa57ee985b8b6bf256a577810b83c53acf4fb0e6844a24",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "GPU tone consumer",
    "run": 46871950511,
    "job": 143428128838,
    "head": "c52c2cc31e7de2678645e124cad7bd88381a7ced",
    "backend": "Lavapipe",
    "observations": "432 vec4/280 controls",
    "host_sha256": "b478776c638e22ef2084da96669d852b09f205d0e9bc36717201960b9151f0b6",
    "guest_sha256": "b478776c638e22ef2084da96669d852b09f205d0e9bc36717201960b9151f0b6",
    "artifact": {
      "id": 15599580679,
      "reported_sha256": "f889f1cec7eab62d792a9fc15f8e048ff3be033e55f5d98e367cbe744959a5dc",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Float raster",
    "run": 46875361639,
    "job": 143439994975,
    "head": "7d9636ba6eb8609f08c9e823bed3d9c0acbc399a",
    "backend": "Lavapipe",
    "observations": "432 بكسل/280 controls",
    "host_sha256": "70fb022b8cac2e082b5a3fa1dc7b361419782f39b49b7852479c46db812a48d9",
    "guest_sha256": "70fb022b8cac2e082b5a3fa1dc7b361419782f39b49b7852479c46db812a48d9",
    "artifact": {
      "id": 15598793648,
      "reported_sha256": "ce90558e3b7dd7350f055dc614777e2635be00124c124340462c838b5e0f4062",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "Float raster comparator",
    "run": 46876790585,
    "job": 143444983006,
    "head": "1840781a5d9003cde4496a05f2fff2b437410159",
    "backend": "SwiftShader",
    "observations": "46/46 سطر مطابق",
    "host_sha256": "70fb022b8cac2e082b5a3fa1dc7b361419782f39b49b7852479c46db812a48d9",
    "guest_sha256": "70fb022b8cac2e082b5a3fa1dc7b361419782f39b49b7852479c46db812a48d9",
    "artifact": {
      "id": 15601240772,
      "reported_sha256": "5ae0b23aab6bf489bfc4efcffcacb859a9a29e9af2c9784c706e3966417e5703",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "8-bit color",
    "run": 46878614989,
    "job": 143451357838,
    "head": "0f47161a50a7f5b8d8104fe22342260f804ed97a",
    "backend": "SwiftShader",
    "observations": "1728 بكسل/864 controls",
    "host_sha256": "ddf9297db603e992532a622b4ed9928061add1c6add823c89e4e1fbaa47919f0",
    "guest_sha256": "ddf9297db603e992532a622b4ed9928061add1c6add823c89e4e1fbaa47919f0",
    "artifact": {
      "id": 15600568592,
      "reported_sha256": "175a11c731c7ce33d7ffa01cc7a0714db56c0c46e7e0bf2f6361641805ea726c",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  },
  {
    "name": "8-bit comparator",
    "run": 46880116247,
    "job": 143456598453,
    "head": "7d6e173601011eecc42fd2c5808dfc5d1d507667",
    "backend": "Lavapipe",
    "observations": "49/49 سطر مطابق",
    "host_sha256": "ddf9297db603e992532a622b4ed9928061add1c6add823c89e4e1fbaa47919f0",
    "guest_sha256": "ddf9297db603e992532a622b4ed9928061add1c6add823c89e4e1fbaa47919f0",
    "artifact": {
      "id": 15602553892,
      "reported_sha256": "f3c86a752318f700efdeadf1cbb770099ff2b5a60aea6c03eb0499c56b6282d1",
      "archive_verified": false
    },
    "scope": "authored_android_x86_64_offscreen",
    "conclusion": "success"
  }
]
```
