# مراجعة مستقلة لعقد رسم WM01 D — 4 ديسمبر 2026

النطاق: مراجعة مصدر فقط، دون أصول أو Unity أو جهاز أو رسم اللعبة. مصدر عامل المجسمات للقراءة فقط عند [a4d04bc43119](https://github.com/alwansan/raf/commit/a4d04bc43119612403f9abdc050454f3b68131df). الضوابط العشرة نجحت في [47244047183/job144742436306](https://github.com/alwansan/raf/actions/runs/47244047183/job/144742436306).

## WM01_D_MIXED_EDGE_REPRESENTATION

في [d_draw_slot_contract.py](https://github.com/alwansan/raf/blob/a4d04bc43119612403f9abdc050454f3b68131df/tools/white_mesh_batch/d_draw_slot_contract.py)، تسمح plan بقائمة أو tuple لكل هوية، ثم تتحقق من تفرد خانة الهدف بالمقارنة المباشرة `sum(k == source_edges[target_slot] for k in source_edges) == 1`. القائمة والـtuple المتساويان عنصرياً لا يتساويان في Python. لذا لا تُحسب الهوية المكررة عند اختلاف الحاوية. هذه ثغرة منطقية في حارس التخطيط المؤلف فقط، وليست إثبات وجود مدخل مماثل في الأصل أو قبول دورة A/B/A كاملة. باقي الحراس، ومنها منع مشاركة shader meta والتحقق من الهوية الفعلية، مستقلة.

أعدت تنفيذ المنطق المنقول من المصدر محلياً. المثال التالي لإعادة الإنتاج داخل checkout العامل المثبت:

```python
from tools.white_mesh_batch.d_draw_slot_contract import plan

ranges = [(0,3,0,0,0,3), (6,3,0,0,3,3), (12,3,0,0,6,3)]
for name, edges in [
    ("unique", [("a",1), ("b",2), ("c",3)]),
    ("same_type_duplicate", [("b",2), ("b",2), ("c",3)]),
    ("mixed_type_duplicate", [("b",2), ["b",2], ("c",3)]),
]:
    try:
        plan(edges, edges, 1, ranges, ranges, 0, 18, 9)
        print(name, "ACCEPTED")
    except ValueError as e:
        print(name, "REJECTED", str(e))
    print("canonical_target_count",
          sum(tuple(k) == tuple(edges[1]) for k in edges))
```

| مدخل اصطناعي | العدد الحقيقي للهدف | النتيجة المحلية |
|---|---:|---|
| unique | 1 | ACCEPTED |
| same_type_duplicate | 2 | REJECTED draw_target_slot_not_unique |
| mixed_type_duplicate | 2 | ACCEPTED (غير صحيح لحارس التفرد) |

التوصية لعامل WM01: تحقق صراحة من نوع وشكل كل edge في المصدر والتصدير، ثم وحّد تمثيل الهوية إلى زوج tuple قبل مقارنة ترتيب الحواف وحساب التكرار. بديل أشد: افرض نوعاً واحداً متسقاً في العقد وارفض النوع المخالف صراحة. أضف negative controls لكلا تمثيلي الهدف، واختباراً موجباً للترتيب الصحيح، واختبارات للأنواع غير المقبولة؛ لا تخفف شروط إغلاق التبعيات أو تطابق submesh أو SHA أو الرجوع. تحقق أيضاً من إثبات الهوية الأصلية ومن صحة قيم الفهارس/vertex بواسطة المستدعي قبل السماح بالرسم؛ descriptor extent وحده لا يثبت صلاحية بيانات index buffer.

لا تعديل لفرع WM01 أو GT. لم يُثبت أثر في مسار الرسم الأصلي؛ لا مرشح Android مؤهل جديد. يجب على العامل صاحب الفرع تطبيق التصحيح في فرعه والتحقق من ضوابطه. لا إعادة لنتائج Cache المكتملة ولا XAPK.
