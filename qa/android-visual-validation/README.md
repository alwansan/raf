# مختبر RAFT البصري على Android

المختبر البصري مستقل عن استعادة GT ومختبر بنية محاكي Android. الكتابة على `qa/android-visual-validation` فقط، والفرعان الآخران للقراءة. التعاون اختياري عبر روابط commits وActions والتقارير داخل المستودع؛ لا انتظار أو اعتماد إلزامي. لا XAPK إنتاج، لا أصول أو أسرار أو لقطات خاصة، لا تجاوز حماية أو force push. فرّق اختبار المحاكي عن إثبات هاتف ARM64 أصلي.

الهدف: نقل مرشحات الإصلاح من اختبارات المصدر وUnity Editor إلى تجارب Android مرئية وقابلة للإعادة، باستخدام APK تشخيصي صغير. نتائج المختبر لا تغلق بوابات الاستعادة ولا تستبدل تجربة الهاتف.

ابدأ من [الخطة](PLAN_AR.md)، وراجع [الذاكرة](MEMORY_AR.md) و[رسالة الاستعادة](RESTORE_AR.md). مراجع [محاكي Android](https://github.com/alwansan/raf/tree/qa/android-emulator) و[استعادة GT](https://github.com/alwansan/raf/blob/feature/android-native-port/clients/GT/RESTORE_AR.md).

## الحالة الحالية
خط الأساس المؤلف مكتمل (4/4). [التسليم وشروط قبول المرشح](HANDOFF_AR.md) و[فهرس الأدلة](BASELINE.json). لا مرشح Android أصلي مؤهل؛ لا تعني النتيجة استعادة RAFT.
