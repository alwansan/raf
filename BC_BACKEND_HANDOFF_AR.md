# RAFT — خلاصة أدلة BC للعميل GT ومختبر المرئيات
2 ديسمبر 2026 — مختبر qa/android-emulator فقط، مدخلات مؤلفة، دليل اختياري.

## قرار استخدام الدليل
- `-gpu lavapipe` مع Android API35 x86_64 واسم VkPhysicalDevice مثبت llvmpipe، وليس الهاتف. استخدم هذا الخيار في اختبار BC مختبري جديد ولا تغير إعدادات إنتاج اللعبة.
- إعلان textureCompressionBC أو نجاح raw roundtrip وحدهما لا يثبتان صحة العينة. لا تستنتج فساد أصول اللعبة من أصفار SwiftShader. لا تفرض تحويل BC إلى RGBA8 أو تعديل شيدر بسبب هذا الدليل.
- ARM64 الأصلي مؤجل للمالك بعد اكتمال العمل؛ Native Bridge ليس جهازاً أصلياً. لا XAPK أو انتظار إلزامي من GT.

## سلسلة الأدلة الفعلية
| التنفيذ | البيئة | النتيجة المحدودة |
|---|---|---|
| [46810400920](https://github.com/alwansan/raf/actions/runs/46810400920/job/143218865223) | GLES3 SwiftShader | DXT1/DXT5 غير معلنين؛ RGBA8 مرجعي ناجح، لا direct compressed upload |
| [46811545570](https://github.com/alwansan/raf/actions/runs/46811545570/job/143222736214) | CPU decode ثم GLES3 | 12 decoded uploads و36 رفض طول، لا direct compressed upload |
| [46823929949](https://github.com/alwansan/raf/actions/runs/46823929949/job/143264199305) | Vulkan SwiftShader | 192/192 RGBA8؛ 192/192 BC صفرية (176 مخالفة و16 شفافة صحيحة) |
| [46825319114](https://github.com/alwansan/raf/actions/runs/46825319114/job/143268826171) | Android Vulkan SwiftShader | raw224/224؛ RGBA8 96/96؛ BC 8/96؛ فصل submit لم يحل القراءة |
| [46826475679](https://github.com/alwansan/raf/actions/runs/46826475679/job/143272679628) | Linux native Lavapipe | raw224/224 و192/192 pixels و12/12 routes؛ SPIR-V مطابق |
| [46827847902](https://github.com/alwansan/raf/actions/runs/46827847902/job/143277260454) | Android Vulkan Lavapipe | raw224/224 و192/192 pixels و12/12 routes؛ executable مطابق SwiftShader |
| [46829177501](https://github.com/alwansan/raf/actions/runs/46829177501/job/143281677161) | Android Vulkan Lavapipe | BC3/RGBA8 2 layers ×3 mips، 528/528 bytes، 40/40 cases، 528/528 pixel observations |
| [46830573438](https://github.com/alwansan/raf/actions/runs/46830573438/job/143286327662) | Android Vulkan Lavapipe | BC3/RGBA8 Fragment + actual blend؛ 14/14 cases و224/224 pixels، max_error=0 |
| [46831901891](https://github.com/alwansan/raf/actions/runs/46831901891/job/143290785706) | Android Vulkan Lavapipe | BC3/RGBA8 fractional LOD0.25/1.25، 40/40 cases و640/640 pixels، max_error1، raw528/528 |
| [46833268046](https://github.com/alwansan/raf/actions/runs/46833268046/job/143295350097) | Android Vulkan Lavapipe | BC3/RGBA8 UNORM/SRGB، 10/10 cases و160/160 samples، 80/80 BC/RGBA parity max_error0، 64/64 alpha pairs، raw160/160 |
| [46834648328](https://github.com/alwansan/raf/actions/runs/46834648328/job/143299977217) | Android Vulkan Lavapipe | direct BC3 AG normal/light، 12/12 cases و192/192 observations، 96/96 BC/RGBA pairs max_error0، raw160/160 |
| [46836072120](https://github.com/alwansan/raf/actions/runs/46836072120/job/143304718618) | Android Vulkan Lavapipe | indexed BC3 tangent mesh، 12/12 cases و192/192 pixels،96/96 BC/RGBA pairs، max_error0 |
| [46837530945](https://github.com/alwansan/raf/actions/runs/46837530945/job/143309567102) | Android Vulkan Lavapipe | reflected nonuniform BC3 mesh،12/12 cases،192/192 pixels،96/96 BC/RGBA pairs،max_error0 |

المقارنة الحاسمة بين 46825319114 و46827847902: emulator37.3.10.0 build16970787، host/guest executable SHA256 `6d6753a0be1c777348d56d391f7e1a3119b0a1405e27877109df1c84f8109708`، SPIR-V `df3d1034aa5b744f4a193a4642cd30260aa5173389658d2fd40b64255167bb55`، raw224 مطابق. فقط اختلاف البيئة/backend مثبت عملياً، لا تحديد وظيفة driver المعيبة.

اختبار الجسيمات: texture BC3 alpha0/85/170/255 على خلفية30,60,90,255. Normal/restored black_rgb=0، no-blend وforced opaque ينتجان4 black/16 لكل صيغة، مع 12/16 اختلافاً عن baseline. Wrong layer/mip16/16. لا استنتاج أن Fire34 الأصلي يملك الحالة نفسها.

## نهاية الدفعة BC الحالية
Reflected nonuniform scale نجح؛ هذه السلسلة تغطي direct BC1/BC3، array/mip/filter/sRGB/alpha/normal/tangent/reflected nonuniform transform في fixtures المؤلفة فقط. لا إعادة ناجح بلا سؤال سببي، لا إثبات Unity أو أصول أو native ARM64. انتقل المختبر إلى depth/shadow Vulkan، وهو مسار مستقل لا شرط لإكمال GT. راجع README وLAB_EVIDENCE_AR.md؛ artifact digests من metadata وليس ZIP مفكوكاً.

## تنبيه دقة العينات وحدود الشفافية — 3 ديسمبر 2026
[46975112184/job143800256362](https://github.com/alwansan/raf/actions/runs/46975112184/job/143800256362): تشخيص BC3 مؤلف على Android Lavapipe، نقل144B لكل ترميز مطابق،189 عينة،63/63 Alpha متساوية بين sRGB/UNORM،فرق أقصى RGB2 وAlpha1، إعادة بناء64/64 بكسلاً من العينات المقاسة مع بقاء10/64 مخالفة للمرجع المثالي. جميع30 قيم Alpha المستوفاة بين الطرفين أقل بدرجة من المثالي في هذا الـfixture فقط؛33 قيمة طرفية مطابقة. لا تعميم على BC3 الأصلي أو تعديل قيم الشيدر/الـcutoff، ولا قبول صارم. اختبار مصفوفة وحدود cutoff مستقل مجهز؛ راجع README. لا إعادة مسار BC على SwiftShader دون سؤال سببي جديد.

[46976940207/job143806967586](https://github.com/alwansan/raf/actions/runs/46976940207/job/143806967586): قياس حدود cutoff يؤكد3 اختفاءات من704 بكسلات عند الحد الشامل و148 اختلافاً عن المرجع المثالي،إعادة البناء من العينات704/704. لا تعديل cutoff الأصلي أو فرض RGBA8. مقارنة RGBA8 المفكوك حسابياً لنفس كتل BC3 (دون استخدام العينات المقاسة لتكوين الحمولة) مجهزة لفصل sRGB عن الضغط؛ لا نتيجة فعلية بعد.

[46978771593/job143813613653](https://github.com/alwansan/raf/actions/runs/46978771593/job/143813613653): المقارنة المؤلفة المتطابقة في الحمولة الدلالية (BC3 وRGBA8 مفكوك حسابياً) نجحت تشخيصياً،378 عينة و384/384 تنبؤ تركيب. RGBA8_UNORM مطابق63/63،RGBA8_SRGB فرق RGB حتى1 وAlpha صفر،BC3_SRGB فرق RGB حتى2 وAlpha1؛مقارنة sRGB بين التخزينين14 RGB و30 Alpha من63. عند حد الشفافية BC3=33 وRGBA8=36،التكرار نفس3 مواضع. لا تعميم على أصول اللعبة، لا تعديل cutoff أو تحويل صيغة، الفشل الصارم السابق محفوظ. لا تكرار BC دون سؤال جديد.

3 ديسمبر 2026: إغلاق إعادة SwiftShader NPOT بلا متغير جديد بعد انهيار عملية المحاكي المؤكد [46993801109](https://github.com/alwansan/raf/actions/runs/46993801109/job/143867607407)،لا تعميم على BC أو Vulkan الأصلي. اختبار BC3 chain-link الجديد على Lavapipe فقط: سلسلتان مستقلتان و2 مستهلك/4 أطوار،168/168 تحقق endpoint حسابي،672 عينة مخططة؛ملف README وTERRAIN_HANDOFF_AR يحددان القبول والتراجع،التنفيذ معلق.

3 ديسمبر 2026: [46995305678](https://github.com/alwansan/raf/actions/runs/46995305678/job/143872951246) BC3 chain-link PASS فعلياً672/672 عينة و2688 كلمة و168 مستعادة. اختبار snapshot الجديد يختبر نسخ binding0 الفعلي مع بقاء الصورة السابقة لدى المستهلك المنسوخ إلى أن يُحدث صراحةً؛90 dispatch/1260 عينة/3 writes/4 copies مخططاً،نفس البيانات المؤلفة المقبولة. Lavapipe فقط؛لا إعادة SwiftShader المحجوبة بلا سبب جديد،لا أصل أو دمج إنتاج.

3 ديسمبر 2026: [46996756324](https://github.com/alwansan/raf/actions/runs/46996756324/job/143878136254) BC3 descriptor snapshot PASS 1260/1260 عينة و252 مستعادة. اختبار scope الجديد يستخدم أربعة عناصر داخل binding واحد مع اختيار غير متجاور ومقارنة تحديث واسع وعكس محدود؛120 dispatch/1680 عينة/8 writes/14 elements مخططاً،نفس الخامات المؤلفة المقبولة. Lavapipe فقط،لا تكرار SwiftShader المحجوب ولا أصل أو دمج إنتاج.

3 ديسمبر 2026: [46998266134](https://github.com/alwansan/raf/actions/runs/46998266134/job/143883499278) BC3 descriptor scope PASS 1680/1680 عينة و336 مستعادة. اختبار sampler الجديد يستخدم binding صورة مستقل عن binding sampler،ضابط maxLOD/التفاف مع ثبات الخامة وبقية المستهلكين،106 فرقاً حسابياً متوقعاً/336 مستعادة. Lavapipe فقط،التنفيذ معلق ولا أصل أو دمج إنتاج.

3 ديسمبر 2026: [46999749832](https://github.com/alwansan/raf/actions/runs/46999749832/job/143888773992) BC3 separate image/sampler PASS 1680/1680 عينة و336 مستعادة. اختبار raster الجديد يستخدم سلسلتي BC3_UNORM endpoint-only ومرجعين مستقلين لأربعة مثيلات،512 نقطة/16 draw/128 مستعادة مخططاً،ضابط force0 يثبت أثر المستويات الأدنى وحدها في العينة. Lavapipe فقط،التنفيذ معلق،لا دمج أصل أو XAPK.

3 ديسمبر 2026: [47001128551](https://github.com/alwansan/raf/actions/runs/47001128551/job/143893744366) BC3 chain raster PASS 512/512 و128 مستعادة. اختبار cache الجديد يختبر نسخة مشتقة عبر vkCmdCopyImage مع ثبات المصدرين وحراسة غير المستهدف،72 dispatch/1008 عينة/12 منطقة نسخ/384 بايت مخططاً. لا استنتاج عن preload atlas الأصلي ولا تشغيل SwiftShader المحجوب،التنفيذ معلق.

3 ديسمبر 2026: [47002544017](https://github.com/alwansan/raf/actions/runs/47002544017/job/143898799988) BC3 derived cache PASS1008/1008 و168 مستعادة. اختبار ordered-copy الجديد يفرق بين نفس multiset وترتيب الوجهات ويختبر التكرار والانتقاء والتراجع،22 regions/640B/1008 عينة مخططة،Lavapipe فقط. لا دمج أصل ولا XAPK.

3 ديسمبر 2026: [47003931592](https://github.com/alwansan/raf/actions/runs/47003931592/job/143903768846) BC3 ordered cache PASS1008/1008 و168 مستعادة. dual الجديد يفصل نسختين مشتقتين،فحص دفعة كاملة قبل النسخ ورفض stale متأخر ثم ضابط نسخة قديمة وتراجع؛1008 عينة/24 regions/576B مخططاً. Lavapipe فقط،لا أصل أو XAPK.

3 ديسمبر 2026: [47005345730](https://github.com/alwansan/raf/actions/runs/47005345730/job/143908855312) dual PASS1008/1008 و168 مستعادة،8 controls. اختبار pitch الجديد نقل BC3 متعدد الطبقات مع صفوف وارتفاع طبقة padded وقراءة مستقلة،7 upload/9 read regions و504 عينة مخططة،CPU-only negative pitch interpretation. Lavapipe فقط،التنفيذ معلق ولا أصل أو XAPK.

3 ديسمبر 2026: [47006684879](https://github.com/alwansan/raf/actions/runs/47006684879/job/143913582454) padded staging PASS504/504 و2304 padding و168 مستعادة. edge الجديد يختبر imageOffset/extent على حافة BC3 غير المتعددة لأربعة،4 patch calls/96B/840 عينة مخططة مع حراسة كاملة،Lavapipe فقط. لا أصل أو XAPK.

3 ديسمبر 2026: [47007973017](https://github.com/alwansan/raf/actions/runs/47007973017/job/143918087730) edge PASS840/840 و168 مستعادة. generation الجديد يختبر تخصيص A/B/A فعلياً تحت هوية منطقية مؤلفة ثابتة،6 descriptor writes و4 blocked retire و1176 عينة مخططة. لا استخدام كائن متلف،Lavapipe فقط،لا أصل أو XAPK.

3 ديسمبر 2026: [47009446988](https://github.com/alwansan/raf/actions/runs/47009446988/job/143923181554) generation PASS1176/1176 و168 مستعادة. swizzle الجديد يستخدم صورة BC3 واحدة وخمس views فعلية،مقارنة تحويل القنوات في view والشيدر،ضابط double-remap/all ONE،84 dispatch/1176 عينة مخططة. لا تعويض ألوان ولا أصل أو XAPK،Lavapipe فقط.

3 ديسمبر 2026: [47010870017](https://github.com/alwansan/raf/actions/runs/47010870017/job/143928063387) component mapping PASS1176/1176 و168 مستعادة. format الجديد يستخدم VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT وBC3_UNORM/SRGB views على نفس الصورة بالاتجاهين،مرجع ثابت لكل صيغة،256 عينة و192 زوجية و64 مستعادة مخططة. لا تعويض ألوان أو استنتاج عن الأصل؛Lavapipe فقط.

3 ديسمبر 2026: [47012198981](https://github.com/alwansan/raf/actions/runs/47012198981/job/143932603061) mutable format PASS256/256 و192 pair exact و64 restored. color-route الجديد يجمع صيغة العرض وتبديل R/A الفعلي والشيدر،256 عينة و32 ضابط ترتيب gamma مخططاً،مع exact route equality. Lavapipe فقط،لا أصل أو XAPK.


## BC3 color-route actual PASS / offline alpha sensitivity — 3 ديسمبر 2026

- [47013541877/job143937197742](https://github.com/alwansan/raf/actions/runs/47013541877/job/143937197742) SUCCESS on `c16a06231366d054aae6268794e9288b54c40fe6`: 256 samples/1024 words, 192 exact route pairs, 32 restored, 32 wrong-order nearest rejects, max ideal error0/1 (nearest/linear), raw32B/64 guard, eight image writes. llvmpipe LLVM21.1.8; host=guest SHA256 `53b7d98aba6d052b8b5b48da28c92361fe67b69924a7184fc7858708466a983a`. [Smoke47013541805](https://github.com/alwansan/raf/actions/runs/47013541805) SUCCESS7/7. Artifact15673998954 reported digest sha256:40d33f705751772f203601ebf5fbee672785f9e0de64c6e16e6a98639fe3ae3c; ZIP not independently opened.
- [Independent measured log](qa/evidence/bc_color_route_47013541877.json), [offline checker](qa/audit_bc_color_route_evidence.js): 39 records, 256 samples, packed endpoint oracle and exact route equality, six mutated controls rejected. Exhaustive 256 integer alpha cutoffs on measured codes: original_unorm_srgb/mode0 0/256, max 0/16; original_unorm_srgb/mode1 0/256, max 0/16; unorm_swap/mode0 157/256, max 8/16; unorm_swap/mode1 142/256, max 8/16; srgb_swap/mode0 184/256, max 8/16; srgb_swap/mode1 93/256, max 10/16; swapped_unorm_srgb/mode0 90/256, max 8/16; swapped_unorm_srgb/mode1 95/256, max 12/16; view_shader/mode0 0/256, max 0/16; view_shader/mode1 0/256, max 0/16; double_swap/mode0 0/256, max 0/16; double_swap/mode1 0/256, max 0/16; restored/mode0 0/256, max 0/16; restored/mode1 0/256, max 0/16. Original alpha unchanged across formats; swapped red-as-alpha can change classification. Offline classification only, not new GPU discard or recommended original material correction. No new emulator run intentionally requested, no original resources, GT writes, native ARM64 or XAPK. Next GPU work requires distinct question rather than repeating successful probe.


## BC3 channel routing: actual fragment cutoff diagnostic prepared — 3 ديسمبر 2026

- GT read-only [47013685687/job143937691752](https://github.com/alwansan/raf/actions/runs/47013685687/job/143937691752): authored full cohort Unity public196/196 A/B/A, six saved BC3 chains, byte rollback; binary preload_population_mismatch at A remains unresolved; sentinel experiment prepared. No original linkage proven.
- New `qa/bc_chain_cutoff_route_probe.{c,vert,frag,sh}`, independent packed-block validator and scoped workflow. Same immutable synthetic endpoint block as actual 47013541877, four real UNORM/SRGB views, eight binding phases, true fragment discard into RGBA8 marker/clear attachment without blend; two sampling modes, nine inclusive integer cutoffs and two strict cutoffs (64/192). Explicit quantization is diagnostic only, not original material threshold. Exact masks/marker bytes, 176 draws/2816 pixels, 1760 exact pair pixels/352 restored, 32B raw/64 raw guard/5632 raster guard bytes, eight image writes planned. Independent packed JS oracle agrees with classification of prior measured 256 samples across all2816 positions; expected aggregate differences {"u_identity__u_view_swap":80,"s_identity__s_view_swap":74,"u_view_swap__s_view_swap":56}. C/GLSL/SPIR-V/guest not yet observed. No source assets, GT writes, production correction, ARM64 native or XAPK; Lavapipe only.


## BC3 fragment cutoff actual PASS / terrain alpha independent axis sampler — 3 ديسمبر 2026

- [47016224700/job143946251842](https://github.com/alwansan/raf/actions/runs/47016224700/job/143946251842) SUCCESS on `9b5e7c8f8f549fbed16979678b10a5be454d43bb`: KVM usable, llvmpipe LLVM21.1.8 Vulkan1.3.0, host=guest SHA256 `60c8877ab924f8b8962379b10ba3e613600d65748773f47e3326e8ee3c90c55d`. 176 actual graphics draws/2816 pixels/1760 exact pair comparisons/352 restored; measured coverage deltas80/74/56 matched independent oracle. Raw32B/64 guards,5632 raster guard bytes,8 image writes,0 errors. Artifact15676339478 reported SHA256 `4bc1c8c1703d720e1da9e250c3be5dae1e1131314493faca9de97dade33e2dc6`, ZIP not independently opened. [Smoke47016224611](https://github.com/alwansan/raf/actions/runs/47016224611) SUCCESS7/7. Integer quantized cutoff is authored diagnostic, not original threshold.
- GT read-only [47014996144/job143942134800](https://github.com/alwansan/raf/actions/runs/47014996144/job/143942134800): sentinel diagnostic PASS but five saved preload lists empty; authored dependencies lost on save/reload, original terrain cohort withheld. Independent native alpha sampler audit prepared396 observations (filter/aniso/mip bias/U/V/W), actual pending. No claim of original mapping or runtime.
- New `qa/vk_terrain_alpha_wrap_probe.{c,comp,sh}`, independent full-row Python validator and scoped workflow. Same authored 8 layers/two 4x4 alpha maps, different UV grid spanning beyond both axes, fixed shader and payload; only actual sampler descriptors change. Ten cases: first U/V repeat separately, second U/V mirror separately, mixed/swapped axes, W-only control, both repeat and restored. Ten linear samplers plus one nearest for immutable layer texelFetch. 640 positions/30720 exact words; independent rational and BigInt oracle match640/640, expected deltas (layer,weight,sum,material,total,first,second) [["normal",0,0,0,0,0,0,0],["first_u_repeat",0,36,36,33,36,36,0],["first_v_repeat",0,34,32,32,34,34,0],["second_u_mirror",0,24,24,24,24,0,24],["second_v_mirror",0,24,24,21,24,0,24],["mixed_axes",0,54,54,51,54,47,47],["swapped_axes",0,52,50,50,52,47,45],["w_only",0,0,0,0,0,0,0],["repeat_both",0,55,55,54,55,55,53],["restored",0,0,0,0,0,0,0]]. 64 W-invariant and64 restored, initial/final raw1280B/128 guard, all 640 measured full rows retained. No anisotropy, mip bias or Unity mode inference; C/GLSL/SPIR-V/actual pending. Lavapipe only, no original assets, GT writes, native ARM64 or XAPK.
