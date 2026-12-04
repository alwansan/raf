# WM01 — تسليم إصلاح مراجع الخامات إلى GT (دليل محدود، لا دمج تلقائي)

## النتيجة المثبتة

- [47182246063](https://github.com/alwansan/raf/actions/runs/47182246063): إضافة مزود ZIP2 أصلي واحد بحجم 388054288 بايت ضمن staging محدود؛ 283/283 Texture2D مطابقة المصدر (230 RGBA raw + 53 DXT5nm semantic)، 3018 mip levels source-observed، 559/559 روابط أصلية. الفشل كان شرط delta قديم، وليس فشل بكسلات. [إيصال](actual-47182246063.json).
- [47189399734](https://github.com/alwansan/raf/actions/runs/47189399734): بعد إضافة المزود، إصلاح خمسة flipbook meta فقط (أربع خامات class187 مستعادة + واحدة موجودة مسبقاً ببيانات inline). 30/30 طبقة top mip مطابقة، 31457280 إحداثية، 563/563 رابطاً سابقاً مفقوداً و20 رابطاً إضافياً مثبتة بمصدر PPtr وUV. B46 غير المعدل PASS على 731 Material و4263 slot و2121 external refs. لا تغيير Material أو PNG، rollback exact. [إيصال](actual-47189399734.json).
- [47191425236](https://github.com/alwansan/raf/actions/runs/47191425236): staging المعزول لـ288 PNG/meta من نفس التصدير PASS (261303216 bytes)، B46 PASS، rollback PASS. فشل تشغيل الحاوية لعدم تطابق tag؛ Unity لم يبدأ. [إيصال](actual-47191425236.json). التصحيح [47191478729](https://github.com/alwansan/raf/actions/runs/47191478729).

## حدود تطبيق الدليل في مسار اللعبة

قراءة GT فقط عند commit `d51947abe638c9affa27fedcf782eb898485ac78`، workflow `.github/workflows/raft-unity-editor-android-import.yml` blob `2852478a8ade78ba30b9c6b849b4085479158519`:
- إعداد إنتاج GT يقوم أصلاً بمرحلة `gt_zip2_export_resources --profile full` (السطر 289 تقريباً)، مع `audit_texture_stream_coverage`؛ لا تفترض أنه يفتقد مزود WM01 لمجرد غيابه في staging المحدود. أثبت وجود المصدر في تشغيل الإنتاج الفعلي قبل أي تدخل.
- GT يصدر Texture2DArray native باستخدام `--native-texture-arrays` (السطر 380)، ويطبق BC3 decoder patch، ثم `gt_write_unity_array_import_contract` مع تحقق أصلي للـarrays (السطر 426 وما بعده). **لا تنقل flipbook metadata كإصلاح إلى الأصول native**، ولا تستبدل mip chains بملفات PNG لمجرد نجاح B46 هنا. كل مسار يحتاج فحصه الفعلي.
- GT يشغل B46 read-only بعد استعادة الخامات والشيدرات (السطر 3857). حد القراءة العام 4 MiB واستثناء native Texture2D محدود 16 MiB؛ احتمال رفض native class187 كبيرة يحتاج إيصال فشل حقيقي وتصنيفاً دقيقاً، وليس سبباً مثبتاً هنا. لا تخفف الحارس.
- WM01 أثبت exact source→bounded export فقط، لا يدعي اكتمال 40 مشهداً أو نجاح Vulkan runtime أو عودة ألوان meshes داخل اللعبة. لا أصول خاصة أو GUID ثابتة من export مختلف؛ يجب الاشتقاق من نفس trace لكل تشغيل.
- بوابة الانتقال: اختبار استيراد 288 هدفاً في Unity Android، ثم إثبات binding لمادة/مجسم أصلي على المصدر وUV/shader، ثم مقارنة مشهد أصلي A/B/A على Android، مع حفظ الأصول الأصلية والتحكم والرجوع. دمج أو إنتاج XAPK من صلاحية مسار GT بعد التحقق الكامل، وليس WM01.

جميع إجراءات WM01 على `experiment/white-mesh-batch`؛ GT قراءة فقط.

## تحديث Unity Android المثبت
[47191478729](https://github.com/alwansan/raf/actions/runs/47191478729) SUCCESS، [إيصال](actual-47191478729.json): استيراد 288/288 الأصلية PNG/meta مع تطابق الهوية والنوع والأبعاد وعدد الـmips، لا lower mip byte equality أو runtime. المرحلة التالية actual Material saved-slot A/B/A على 583 source slots؛ ليست proof للعبة أو native arrays في GT.

## تحديث Material الفعلي
[47196678253](https://github.com/alwansan/raf/actions/runs/47196678253) SUCCESS، [إيصال](actual-47196678253.json): 583/583 Saved PPtrs+UV في 192 Material، A=0 B=583 A2=0، 542/542 API+UV ضمن 178 Material source-linked shader؛ 14 Material/41 slots shader unproved. لا shader binary أو full dependency أو runtime. لا تستنتج أن جميع white meshes صُححت داخل اللعبة.

## تحديد عائق المسار البصري
[47200226319](https://github.com/alwansan/raf/actions/runs/47200226319) SUCCESS census، [إيصال](actual-47200226319.json): 677 MeshRenderer ضمن ستة مشاهد، 672 inactive hierarchy +5 disabled، 0 active/candidate/geometry probes؛ الـ41 slot غير مثبتة shader تعود لـ14 Material builtin. لا تفعّل المجسمات المعطلة اصطناعياً على أنها gameplay. جولة لاحقة توسع source-only إلى 40 مشهداً و42 resource owners، وتفصل local template activity عن runtime.

## نتيجة المشاهد الأصلية الموسعة
[47202227860](https://github.com/alwansan/raf/actions/runs/47202227860) SUCCESS، [إيصال](actual-47202227860.json): 40/40 scenes +42/42 resource owners، 723 source-active MeshRenderer و391 source-active ParticleSystemRenderer، 549 single-material source-linked meshes. 194 source-linked locally active template meshes منفصلة. المرحلة التالية real scene C export؛ لا claim رسم/Android runtime أو أن shader source-link يعني native program.

## نتيجة C وإجراء تصحيح القياس
[47204062045](https://github.com/alwansan/raf/actions/runs/47204062045) SUCCESS [إيصال](actual-47204062045.json): actual original scene graph + full mesh geometry + 6/6 source PPtr/UV typed +3/3 recovered PNG bytes; Dummy shader marker confirmed. historical enabled=false is invalid as a flag inference (BaseLoader scalar string vs bool/int); reobserve canonical original/export values. No activation, real draw or shader restoration claim. Source-route diagnostic next.

## نتيجة source route وتكامل مع GT
[47207271333](https://github.com/alwansan/raf/actions/runs/47207271333) SUCCESS، [إيصال](actual-47207271333.json): source/export renderer enabled true (تصحيح القياس السابق)، 4 passes / 33 routes [8,13,8,4] / 58 programs /8 orphan VS، pass0 VS+FS 2/2 translated. Next WM01 C exact source identity join to GT previously compiled [46615723314](https://github.com/alwansan/raf/actions/runs/46615723314) candidate, regenerate exact SHA and temporary shader-only ABA; no new runtime proof or GT modification.

## عائق source identity
[47209183075](https://github.com/alwansan/raf/actions/runs/47209183075) failed exact GT source identity; [إيصال](actual-47209183075.json). لم يُستبدل shader. WM01 now independently recovers 58 programs/74 bindings/33 routes and builds fresh Android Vulkan bundle. لا نقل شهادة GT للشيدر المختلف.

## الشيدر المختلف Android Vulkan PASS
[47211273074](https://github.com/alwansan/raf/actions/runs/47211273074) SUCCESS؛ [إيصال](actual-47211273074.json): exact source key/name/raw تختلف عن GT؛ 58/58 programs،74/74 parameter records،66/66 offline entries، actual Android Vulkan bundle 33 VS/33 FS exact routes،4 passes/16 properties،0 compile errors/flag mismatches. No actual draw. WM01 next original C shader-only diagnostic ABA with preserved six texture slots; Linux editor Vulkan only, not Android gameplay.

## WM01: actual original scene shader-only visual recovery confirmed
[47214729532](https://github.com/alwansan/raf/actions/runs/47214729532) SUCCESS؛ [إيصال](actual-47214729532.json). One naturally active original scene MeshRenderer (not authored object), original mesh bytes+Material/GUID+6 Texture2D/UV/keywords exact, same-run Android Vulkan 33 routes, Linux software Vulkan diagnostic A/B/A: 5209 changed pixels across two views, chromatic 0→3927→0, 0 magenta-like, 18 captures, exact A2 repeat and bytes rollback. No device/gameplay/PC parity or all consumers claim. Next exact same-shader source batch census/temporary install marker delta, no GT modification.

## WM01 exact shader source batch
[47218156076](https://github.com/alwansan/raf/actions/runs/47218156076) SUCCESS [إيصال](actual-47218156076.json): source exact Shader48 has 5 materials/1772 active MeshRenderers/23 original scenes/15 meshes. C has only one material and14 renderer slots; same-run Android admitted shader-only temporary marker delta verified,26211 others unchanged,exact rollback. 4 materials not in C and1758 scene renderers outside trace. D expand all5 exact material owners and selected5 original active graphs; no claim all1772 repaired.

## D selection correction
[47221653661](https://github.com/alwansan/raf/actions/runs/47221653661) failed at pre-D representative selection; 5 original material identities and full source translation remain confirmed. Unknown whether count or material coverage; corrected exact census distinguishes single/multi and preserves full ordered links. No D or new Android bundle was built. No new draw claim.

## D exact fifth material blocker
[47224802865](https://github.com/alwansan/raf/actions/runs/47224802865) failed only at bounded selection: exact five material graphs, populations 1094/545/121/11/1, last is multi-material; one mesh provider exceeds old 256MiB cap. 12 Texture2D targets have admitted stream descriptors (not yet top pixels). One narrowly scoped full SHA-pinned provider acquisition under existing D 2GiB incremental/6GiB total limits; no new draw or game claim.

## D actual export reached
[47227871251](https://github.com/alwansan/raf/actions/runs/47227871251) exact full large mesh provider545736336 bytes/range841920, total3.96GB, five selected source graphs and successful D export. Verifier failed at generic pre-join ValueError. Narrow exact selected trace map plus explicit phases/full fanout cap census; no Android build or new draw in failed run.

## D selected trace admission
[47230987563](https://github.com/alwansan/raf/actions/runs/47230987563) D export SUCCESS; selected lineage 15/15 renderer/filter/mesh +8/8 material/shader exact, no ambiguity. Fanout rejected sole 142254040-byte .unity >128MiB. Narrow exact selected-scene full-read SHA/size exception; other limits unchanged. No new Android bundle or visual evidence yet.

## D exact five-material success (2026-12-04)
[Actual 47234024034](https://github.com/alwansan/raf/actions/runs/47234024034) [receipt](actual-47234024034.json) on 798d6597b958: 5/5 source Material→Shader links, 5/5 original active graph+geometry, 29 typed source texture slots+UV/16 exact null/0 extra,12/12 source top-pixel semantics (6 raw,6 declared unpack), all ordered multi-material edges. Shader-only marker delta1187 scene slots/1187 renderer objects/5 materials, full exact rollback including large scene, other29931 files protected. Same-run Android Vulkan 33 VS+33 FS [8,13,8,4] zero errors. No new visual draw; do not claim gameplay/whole 1772 population/Android device proof. GT can review this exact source identity and receipt; no merge or production install authorized by this diagnostic evidence alone. Next all native mip chains and sampler proof, then additional visual draw and Android lab candidate.

## Native source-chain evidence
[47238566939](https://github.com/alwansan/raf/actions/runs/47238566939) exact12 streamed textures/134 mips/17476520 bytes,5 BC1 color/1 BC3 color/6 BC3 normal,4 providers, source sampler descriptors; D and Android shader gates repeated PASS. Isolated native-save editor failure before first accepted row, two calibration rows not oracle-verified. Exact deletion semantics and phase isolation prepared; no native or runtime repair claim.
