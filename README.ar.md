# BLACKWALL KnowledgeOps

[English](README.md) · [فيديو فعلي](docs/demo.mp4) · [الصور](docs/gallery.md) · [نتائج الاختبار](docs/verification.md) · [CI](https://github.com/JK-OmarAI/blackwall-knowledgeops/actions)

نظام بحث محلي في سياسات العمل والمستندات. يجمع البحث بالكلمات مع تشابه المعنى عبر MiniLM للإنجليزية وmultilingual E5 للعربية، ويعرض المقطع الداعم ورقم الصفحة والإصدار. إذا كان الدليل ضعيفًا يمتنع عن الإجابة. يعتمد على استخراج المقطع نفسه، ولا يحتاج إلى خدمة ذكاء اصطناعي مدفوعة.

<picture>
  <source media="(max-width: 950px)" srcset="docs/mobile.png">
  <img src="docs/desk.png" alt="KnowledgeOps · واجهة العرض الفعلية">
</picture>

## التشغيل والتجربة

استخدم Python 3.11 وDocker Compose v2 من جذر المشروع. أمر الإعداد ينشئ مفتاحين عشوائيين مرة واحدة ولا يستبدل ملفًا موجودًا.

```sh
python scripts/setup.py
docker compose up -d --build --wait
```

افتح [الواجهة](http://127.0.0.1:8190) واستخدم `TEAM_A_KEY` من ملف `.env` المحلي. لا ترفع المفاتيح. يحتاج البناء الأول للإنترنت لتنزيل الحزم وملفات النموذجين وبيانات Tesseract العربية والإنجليزية والتحقق من بصماتها. الاستدلال محلي.

1. أضف ملفات [الأمثلة](examples) واحدًا تلو الآخر. اسأل بالإنجليزية `What is the first response deadline for priority incidents?` وافتح رابط الصفحة الثانية للتحقق من مهلة الثلاثين دقيقة.
2. اسأل عن ميزانية التدريب السنوية. لا تتضمن الأمثلة هذه المعلومة.
3. أعد رفع ملف معدّل بالاسم نفسه. تعرض إدارة الإصدارات سجل التحديث وتسمح بإعادة تنشيط إصدار سابق أو أرشفة المصدر. النسخ القديمة تظل متاحة لصاحب مساحة العمل.
4. اضغط Lock ثم استخدم `TEAM_B_KEY` للتحقق من استقلال الفهرس الثاني. لكل مفتاح موقع ثابت، فلا تبدّل الموقعين عند تدوير المفاتيح.
5. للإيقاف مع الاحتفاظ بالبيانات شغّل `docker compose down`. لا تحذف وحدة التخزين عند التحديث.

ترقيم PDF يتبع صفحات الملف، أما DOCX وTXT فيعتمدان على فواصل الصفحات الصريحة. تُقرأ صفحات PDF التي تخلو من طبقة نصية محليًا باستخدام Tesseract، بحد أقصى ثماني صفحات مصورة في الملف الواحد. تحمل الإحالات علامة OCR لمراجعتها مقابل الأصل. قد يُرفض التحديث كله عند ضعف الثقة أو اختلاط العربية بالأرقام. لا يغيّر الرفض الفهرس السابق. [نتائج المسح](docs/scan-results.json) و[مثال عربي](evaluation/scans/clinic.pdf). الحد الأقصى ٣ ميبيبايت و٦٠ صفحة للملف. يدعم هذا العرض مساحتين محليتين. يدعم البحث العربية والإنجليزية كلٌّ على حدة، واتجاه النص تلقائي داخل الواجهة الإنجليزية. يوجّه المقطع المختلط إلى العربية. لا توجد ترجمة تلقائية. اختُبرت العربية أيضًا على تسعة ملفات PDF نصية اصطناعية من تخطيط واحد. يعتمد الاستخراج على أشكال الحروف الموضعية وقد يرفض الملف عند غموض الاتجاه. اختبارات المسح منفصلة عن تقييم طبقة النص، ولا تغطي الجداول المعقدة. [ملف تجريبي](evaluation/pdf/ports.pdf) و[النتائج قبل التعديل وبعده](docs/pdf-results.json). أعد فهرسة النسخ القديمة بعد أرشفتها للاستفادة من التصحيح. راجع [القياسات](docs/bilingual-results.json).

للتحديث أعد بناء الحاوية أو شغّل إعداد النموذجين. احتفظ بنسخة من المخزن قبل التحديث. أرشف أي مستندات عربية مفهرسة بالإصدار القديم ثم أعد رفع الملفات الأصلية. إعادة رفع نسخة نشطة مطابقة لا تعيد فهرستها. تظل المتجهات الإنجليزية القديمة صالحة.

## تدفق العمل

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/workflow-mobile.png">
  <img src="docs/visual-architecture/workflow-dark.png" alt="مراحل العمل ومسارات الخطأ">
</picture>

[Diagram JSON](docs/visual-architecture/diagram.json) · [Source trace](docs/visual-architecture/SOURCES.md) · [Workflow SVG](docs/visual-architecture/workflow-dark.svg)

## معمارية النظام

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/architecture-mobile.png">
  <img src="docs/visual-architecture/architecture.png" alt="معمارية النظام">
</picture>

[Architecture SVG](docs/visual-architecture/architecture.svg) · [Mobile layouts and portfolio](docs/gallery.md)

## الاختبارات

شغّل التالي داخل بيئة Python 3.11 معزولة. راجع [نتائج القياس](docs/results.json) و[حدود الأمان وخطوات الاسترجاع](docs/verification.md). لا تستخدم مستندات حساسة قبل تفعيل هوية مؤسسية وتشفير وتدقيق وعزل المعالجة.

```sh
python -m pip install --only-binary=:all: -r requirements-test.txt
python scripts/model.py
python -m pip check
ruff check .
ruff format --check .
node --check web/app.js
python -m pytest -q
python evaluate.py
python evaluate.py confirmation.json
python evaluate.py --check
python pdf_eval.py --check
```

## مراجعة الصفحات الممسوحة

[خريطة القراءة](docs/visual-architecture/scan-routing.svg) · [نتائج كل ملف](docs/challenge.json). تعرض نافذة المراجعة أرقام الصفحات غير المؤكدة عند اكتمال القراءة. قارنها بالأصل ثم ارفع نسخة أوضح بالاسم نفسه. لا يُفهرس جزء من إصدار مرفوض. شغّل `python challenge.py --check` بعد تثبيت النماذج. أصبحت الصفحة العربية التي فقدت سطرًا تُحال إلى المراجعة. في [اختبار جديد من 12 صفحة اصطناعية](docs/verification.md#coverage-check) طابقت أربع صفحات النص الكامل وأُحيلت ثمانٍ للمراجعة، بينها الصفحات العربية الست. راجع الأصل قبل اتخاذ قرار.

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/scan-routing-mobile.png">
  <img src="docs/visual-architecture/scan-routing.png" alt="مراجعة القراءة">
</picture>
