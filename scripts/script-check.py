#!/usr/bin/env python3
"""فاحص السكربت: يكشف مخالفات شروط القناة تلقائياً.

الاستخدام:
    python3 scripts/script-check.py episodes/<الحلقة>/02-draft.md
    python3 scripts/script-check.py <الملف> --strict   # يرجع رمز خطأ إذا اكو مشاكل حمراء
    python3 scripts/script-check.py <الملف> --reel     # ريلز: الطول 45-100 ثانية بدل 15-30 دقيقة

يفحص (المنهج الثالث، studio/style/method.md): العنوان بأول الملف، الطول (15-32 دقيقة)،
طول الجمل، صيغة التواريخ وعددها، السنين الي ترجع لورا، الحروف الأجنبية (الأسماء لازم بالعربي)،
الفصحى، الكليشيهات، "بس" مقابل "وبعدين"، تكرار وعود "بآخر الحلقة"، والمناطق الميتة،
وانقلاب الهوك بأول 60 كلمة، وسؤال التعليقات بالنهاية (studio/style/creators-secrets.md)،
والكلمات الصعبة النطق من studio/hard-words.md.
"""
import os
import re
import sys

MIN_WORDS = 2500   # حد أدنى للحلقة الطويلة (طلبه 2026/12/16)، ويزيد حسب المادة
MAX_WORDS = 4500   # تقريباً 32 دقيقة
REEL_MIN, REEL_MAX = 100, 230   # ريلز: تقريباً 45-100 ثانية
MAX_LINE_WORDS = 35   # الجملة (لحد . ! ؟ أو ...) تنقال بنفَس واحد. تغيّر 2026/12/17 بعد سكربت بلاك روك: جمل تتنفس، مو مقطّعة
WARN_LINE_WORDS = 26
WORDS_PER_MIN = 140
DEAD_ZONE = 350
MAX_DATES = 3        # تواريخ كاملة: بس للأحداث الكبيرة
MAX_TIME_REFS = 12   # كل ذكر لسنة (بلاك روك بيه 11 وماشي حلو)
MAX_TEASERS = 2      # وعود "بآخر الحلقة / راح تعرف"
NARROW_IRAQI = ["طابوگة", "يم", "أكلها", "عقب", "باچر", "الچبير", "هسّع", "شكو", "ماكو شي غير", "دگت", "فد"]
FUSHA_BREAK = ["عاجلاً أم آجلاً", "أثمرت", "إثر", "حيث", "لقد", "إن هذا", "ذلك", "تلك", "سوف"]
NOT_IRAQI = ["كعكة", "بدي", "هلأ", "دلوقتي", "عشان"]
IRAQ_REFS = ["بغداد", "البصرة", "الموصل", "أربيل", "اربيل", "النجف", "كربلاء", "الكرادة", "المنصور", "الشورجة", "الأعظمية", "الكاظمية", "شارع المتنبي", "دجلة", "الفرات", "دولمة", "مسگوف", "مسكوف", "كليچة", "كليجة", "تشريب", "باچة", "قيمر", "كبة", "الكبة", "سامراء", "كركوك", "السليمانية", "الناصرية", "العمارة", "الحلة", "الرمادي", "الفلوجة", "بعقوبة", "الديوانية", "الكوت", "العراقيين", "العراقي", "بالعراق", "العراق"]
TEASERS = ["بآخر الحلقة", "بنهاية الحلقة", "راح تعرف", "راح نعرف", "راح تكتشف", "راح أگولك", "بعدين راح", "خلّيها لبعدين", "بعد شوية راح"]
CONTRAST = ["بس", "بالعكس", "مع إنو", "مع إن", "لكن"]
COMMENT_CALL = ["بالتعليقات", "بالكومنتات", "اكتبلي", "اكتبولي", "گولولي", "گلّي", "گولي"]
# كلمات تبدي بـ"و" وهي مو حرف عطف (حتى ما تنحسب بسلسلة "و... و...")
WAW_WORDS = {"وين", "وكت", "وياه", "وياها", "وياهم", "وياك", "وياكم", "وياي", "ويانا", "وحدة", "وحده", "وحدها",
             "وحدهم", "والله", "وقت", "وجه", "وجهه", "وصل", "وصلت", "وصلوا", "وراه", "وراها", "وزن", "وظيفة",
             "وظيفته", "ولد", "ولاية", "وضع", "وطن", "وسط", "وصف", "وعد", "وثيقة", "وزير", "وكالة", "ورقة"}
REWIND = ["خلي أرجعك شوية لورا", "نرجع للمطار", "نرجع لأول القصة", "خلي نرجع للبداية", "نرجع للمشهد"]

AR = r"\u0621-\u0652\u0671-\u06D3"  # حروف عربية بس (الفارزة وعلامة الاستفهام العربية مو حروف)

# الأسماء تنكتب بالحروف العربية (صاحب القناة يقرا من الآيباد وما يقرا إنگليزي)
LATIN = re.compile(r"[A-Za-z]{2,}")

FUSHA = ["يتوجب", "ينبغي", "آنذاك", "جراء", "وفقاً", "حيال", "غالباً ما", "المفارقة",
         "يخيّم", "يُذكر أن", "لكن ", "الآن", "كثيراً", "ماذا", "لماذا", "كيف ", "حيث ",
         "قام بـ", "تم ", "من خلال", "سوف", "هذه ", "الذي", "التي", "ليس ", "أيضاً"]

CLICHES = ["في عالم مليء", "دعونا نغوص", "رحلة مثيرة", "لا يخفى على أحد", "في الختام",
           "وهنا تكمن المشكلة", "يطرح تساؤلات", "بالختام"]

# تواريخ مكتوبة بالحروف (ممنوع): "20 آب" / "بأيلول 2021"
MONTHS = "كانون الثاني|شباط|آذار|نيسان|أيار|حزيران|تموز|آب|أيلول|تشرين الأول|تشرين الثاني|كانون الأول|يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر"
WORD_DATE = re.compile(rf"\d{{1,2}}\s+(?:{MONTHS})|(?:{MONTHS})\s+\d{{4}}")
BAD_NUM_DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b")  # يوم/شهر/سنة بدل سنة/شهر/يوم


def load_iraqi_white():
    """يقرا جدول "الكلمات الممنوعة" من studio/style/iraqi-white.md: (الكلمة، من وين، البديل، تحذير بس؟)."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio", "style", "iraqi-white.md")
    rows, on = [], False
    try:
        for ln in open(path, encoding="utf-8"):
            if ln.startswith("## "):
                on = ln.startswith("## 3")
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if on and len(cells) == 3 and cells[0] not in ("الكلمة", "---") and not cells[0].startswith("-"):
                rows.append((cells[0], cells[1], cells[2].lstrip("⚠ ").strip(), cells[2].startswith("⚠")))
    except FileNotFoundError:
        pass
    return rows


def load_hard_words():
    """يقرا جدول studio/hard-words.md: (الكلمة الصعبة، البديل السهل)."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio", "hard-words.md")
    pairs = []
    try:
        for ln in open(path, encoding="utf-8"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0] and not cells[0].startswith(("الصعبة", "---")):
                pairs.append((cells[0], cells[1]))
    except OSError:
        pass
    return pairs


def word_re(w):
    return re.compile(rf"(?<![{AR}]){re.escape(w)}(?![{AR}])")


def sentences(ln):
    """يقطع السطر لجمل: النقطة والتعجب والاستفهام والثلاث نقاط وقفات نفَس."""
    return [s for s in re.split(r"\.\.\.|…|—|[.!؟?](?!\d)", ln) if s.strip()]


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    strict = "--strict" in sys.argv
    reel = "--reel" in sys.argv
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    words = text.split()
    red, yellow = [], []

    # 0. العنوان أول سطر
    first = next((ln.strip() for ln in lines if ln.strip()), "")
    if not first.startswith("العنوان"):
        red.append("أول سطر لازم يكون \"العنوان: ...\" وبعده الهوك وبعده السكربت.")

    # 1. الطول
    n = len(words)
    if reel:
        if n < REEL_MIN:
            red.append(f"الطول {n} كلمة (~{round(n * 60 / WORDS_PER_MIN)} ثانية)، الريل أقل شي {REEL_MIN} كلمة (45 ثانية).")
        elif n > REEL_MAX:
            yellow.append(f"الطول {n} كلمة (~{round(n * 60 / WORDS_PER_MIN)} ثانية)، فوق 100 ثانية: الريل الأقصر يكمّلونه أكثر.")
    elif n < MIN_WORDS:
        red.append(f"الطول {n} كلمة (~{round(n / WORDS_PER_MIN)} دقيقة)، الحد الأدنى {MIN_WORDS} (15 دقيقة).")
    elif n > MAX_WORDS:
        yellow.append(f"الطول {n} كلمة (~{round(n / WORDS_PER_MIN)} دقيقة)، فوق 30 دقيقة: تأكد إن كل فصل يستاهل.")

    # 2. طول الجمل: نعد الجملة مو السطر (السطر ممكن يكون فقرة تتنفس بـ... و! مثل سكربت بلاك روك)
    for i, ln in enumerate(lines, 1):
        for s in sentences(ln):
            c = len(s.split())
            if c > MAX_LINE_WORDS:
                red.append(f"سطر {i}: جملة بيها {c} كلمة (الحد {MAX_LINE_WORDS})، حط وقفة (... لو !): {s.strip()[:60]}")
            elif c > WARN_LINE_WORDS:
                yellow.append(f"سطر {i}: جملة بيها {c} كلمة، تأكد تنقال بنفَس: {s.strip()[:60]}")

    # 2b. التقطيع الزايد (جمل كلمة أو كلمتين ورا بعض تشتت المقدّم والمشاهد)
    body = [ln for ln in lines if ln.strip() and not ln.strip().startswith(("العنوان", "الهوك", "السكربت"))]
    frag = [ln for ln in body if len(ln.split()) <= 2]
    if body and len(frag) / len(body) > 0.15:
        red.append(f"تقطيع زايد: {len(frag)} سطر من {len(body)} بيه كلمة أو كلمتين ({round(100*len(frag)/len(body))}%). اكتب جمل كاملة متصلة (الحد 15%).")
    avg = sum(len(ln.split()) for ln in body) / max(1, len(body))
    if avg < 6:
        yellow.append(f"معدل طول السطر {avg:.1f} كلمة: قصير هواي، السرد يصير مقطّع. الأحسن 7-12.")

    # 3. التواريخ
    for i, ln in enumerate(lines, 1):
        if WORD_DATE.search(ln):
            yellow.append(f"سطر {i}: شهر بالحروف ({WORD_DATE.search(ln).group(0)}): عادي بالحچي، بس تأكد يلزم: {ln.strip()[:60]}")
        if BAD_NUM_DATE.search(ln):
            red.append(f"سطر {i}: تاريخ بصيغة يوم/شهر/سنة، لازم سنة/شهر/يوم: {ln.strip()[:60]}")

    # 3b. عدد التواريخ الكاملة (حد أقصى 5 مختلفة)
    full_dates = re.findall(r"(?<!\d)\d{4}/\d{1,2}(?:/\d{1,2})?(?!\d)", text)
    uniq = sorted(set(full_dates))
    if len(uniq) > MAX_DATES:
        red.append(f"تواريخ كاملة هواي: {len(uniq)} تاريخ مختلف (الحد {MAX_DATES}). حوّل الباقي لزمن نسبي (بعدها بـ10 أيام): {', '.join(uniq)}")

    all_time = re.findall(r"(?<!\d)(?:19|20)\d{2}(?:/\d{1,2}){0,2}(?!\d)", text)
    if len(all_time) > MAX_TIME_REFS:
        yellow.append(f"ذكر سنوات وتواريخ {len(all_time)} مرة (الأفضل {MAX_TIME_REFS} أو أقل). المشاهد يضيع: استبدل قسم منها بـ\"بعدها بـ...\".")

    # 3b2. سنين ترجع لورا (97 ثم 96 ثم 99 يلخبط المشاهد)
    years = [int(y) for y in re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text)]
    back = [(a, b) for a, b in zip(years, years[1:]) if b < a]
    if back:
        yellow.append("سنين ترجع لورا: " + "، ".join(f"{a}←{b}" for a, b in back[:6]) + ". خلي الزمن يمشي لگدام، واستخدم \"قبلها بسنة\" بدل رقم.")

    # 3d. وعود "بآخر الحلقة" المكررة (تملّ المشاهد)
    t = sum(len(word_re(x).findall(text)) for x in TEASERS)
    if t > MAX_TEASERS:
        yellow.append(f"وعود \"راح تعرف/بآخر الحلقة\" {t} مرة (الحد {MAX_TEASERS}). بدالها انطي طُعم: جزء من الجواب.")

    # 3c. الرجوع لمشهد البداية بالنص (ممنوع)
    for i, ln in enumerate(lines, 1):
        if any(r in ln for r in REWIND):
            red.append(f"سطر {i}: رجوع لورا بنص الحلقة (ممنوع، التسلسل لگدام بس): {ln.strip()[:60]}")

    # 4. الحروف الأجنبية (ممنوعة)
    for i, ln in enumerate(lines, 1):
        m = LATIN.findall(ln)
        if m:
            red.append(f"سطر {i}: حروف إنگليزية ({', '.join(m[:3])})، اكتبها بالعربي بلفظ سهل")

    # 5. الفصحى والكليشيهات
    for w in FUSHA:
        hits = [i for i, ln in enumerate(lines, 1) if word_re(w.strip()).search(ln)]
        if hits:
            yellow.append(f"فصحى \"{w.strip()}\" بالأسطر: {hits[:8]}")
    for w in CLICHES:
        if w in text:
            red.append(f"كليشيه ممنوع: \"{w}\"")

    # 6. بس / وبعدين
    bas = len(word_re("بس").findall(text))
    then = len(word_re("وبعدين").findall(text)) + len(word_re("وبعدها").findall(text))
    need = 2 if reel else max(6, n // 450)
    if bas < need:
        yellow.append(f"\"بس\" {bas} مرة، المطلوب {need} أو أكثر (تقلب القصة).")
    if then > bas / 3:
        yellow.append(f"\"وبعدين/وبعدها\" {then} مرة: هواي، استبدلها بـ\"بس\" أو \"فلهذا\".")

    # 6ب. قاعدة "بس / لهذا" (تعلّمناها 2026/12/17): الأحداث تنربط بالسبب مو بالتسلسل.
    # 4 أسطر ورا بعض تبدي بـ"و" = سرد "وصار، وصار، وصار" يملّ. حط "بس" لو "لهذا" لو "فـ".
    runs, run = [], []
    for i, ln in enumerate(lines, 1):
        first = ln.split()[0] if ln.split() else ""
        if first.startswith("و") and len(first) > 3 and first not in WAW_WORDS:
            run.append(i)
        else:
            if len(run) >= 4:
                runs.append(f"{run[0]}-{run[-1]}")
            run = []
    if len(run) >= 4:
        runs.append(f"{run[0]}-{run[-1]}")
    if runs:
        yellow.append(f"سلسلة \"و... و... و...\" بالأسطر {runs[:6]}: اربط الأحداث بـ\"بس\" لو \"لهذا\" (سبب ونتيجة، مو تسلسل).")

    # 7. الأسئلة والمناطق الميتة
    count, since_q, block_start, dead = 0, 0, 1, []
    for i, ln in enumerate(lines, 1):
        w = len(ln.split())
        count += w
        since_q += w
        if "؟" in ln or "?" in ln:
            since_q = 0
            block_start = i + 1
        elif since_q > DEAD_ZONE:
            dead.append(f"من سطر {block_start} لسطر {i}")
            since_q = 0
            block_start = i + 1
    if dead:
        yellow.append(f"مناطق ميتة (أكثر من {DEAD_ZONE} كلمة بدون سؤال): {len(dead)}: " + "، ".join(dead[:6]))

    # 8. العراقي الأبيض (studio/style/soul.md): لهجة يفهمها كل عربي، بلا خلط
    for word, origin, alt, soft in load_iraqi_white():
        rx = re.compile(rf"(?<![{AR}])[وفبل]?{re.escape(word)}(?![{AR}])")
        hits = [i for i, ln in enumerate(lines, 1) if rx.search(ln)]
        if hits:
            (yellow if soft else red).append(f"لهجة: \"{word}\" ({origin}) بالأسطر {hits[:6]}: العراقي الأبيض \"{alt}\".")
    prog = [i for i, ln in enumerate(lines, 1) if re.search(rf"(?<![{AR}])عم\s+[يتنأب][{AR}]+", ln)]
    if prog:
        red.append(f"لهجة: \"عم + فعل\" (شامي) بالأسطر {prog[:6]}: العراقي الأبيض \"دا\" (دا يصير).")
    # لسان مرتاح: كلمات طويلة أو بيها حروف ثقيلة ورا بعض
    words = set(re.findall(rf"[{AR}]+", "\n".join(lines)))
    long_w = sorted(w for w in words if len(re.sub(r"^(وال|بال|فال|لل|ال|و|ف)", "", w)) > 9)
    heavy = sorted(w for w in words if re.search(r"[قضظعغحخصط]{3,}", w))  # ثلاث حروف ثقيلة لاصگة ببعض
    if long_w:
        yellow.append("لسان: كلمات طويلة صعبة النطق، الأحسن أقصر منها: " + "، ".join(long_w[:8]))
    if heavy:
        yellow.append("لسان: كلمات بيها حروف ثقيلة ورا بعض: " + "، ".join(heavy[:8]))

    # 9. الهوك بثلاث خطوات (studio/style/creators-secrets.md): سند ← بس ← انقلاب
    hook_start = next((i for i, ln in enumerate(lines) if ln.strip().startswith("الهوك")), None)
    if hook_start is not None:
        opening = " ".join(" ".join(lines[hook_start + 1:]).split()[:60])
        if not any(word_re(w).search(opening) for w in CONTRAST):
            yellow.append("الهوك: أول 60 كلمة ما بيها انقلاب (\"بس\"/\"بالعكس\"...). جرّب: سند ← جملة بس ← انقلاب حقيقي.")

    # 9b. الريل: الضربة بأول جملة (studio/style/method.md القسم 9)
    if reel and hook_start is not None:
        first_hook = next((ln.strip() for ln in lines[hook_start + 1:] if ln.strip()), "")
        if any(first_hook.startswith(w) for w in ("السلام", "اليوم راح", "هلا", "أهلاً", "اهلا", "مرحبا", "شباب")):
            red.append(f"الريل: أول جملة تحية أو مقدمة. ابدي بالضربة (أغرب شي بالقصة): {first_hook[:50]}")
        elif len(first_hook.split()) > 12:
            yellow.append(f"الريل: أول جملة {len(first_hook.split())} كلمة. الضربة الأولى أقصر (12 أو أقل).")
        sc = next((i for i, ln in enumerate(lines) if ln.strip().startswith("السكربت")), len(lines))
        if "؟" not in " ".join(lines[hook_start + 1:sc]):
            red.append("الريل: الهوك ما بيه سؤال. لازم يخلص بسؤال واحد يحمله المشاهد للآخر، وما يحرق النهاية.")
        for i, ln in enumerate(lines, 1):
            if any(x in ln for x in ("حتى أكون أمين", "وآني أشوف إن الفكرة")):
                yellow.append(f"سطر {i}: سطر يطلّع المشاهد من القصة. الأمانة جوه الجملة نفسها (\"حسب كلامه\").")
        rest = " ".join(lines[hook_start + 4:])
        if "؟" not in rest and "?" not in rest:
            yellow.append("الريل: ماكو إعادة جذب بسؤال بعد الهوك (مثل \"طيب شلون عرفوا؟\").")

    # 10. النهاية: سؤال محدد للتعليقات (studio/style/method.md القسم 5ج)
    ending = " ".join(text.split()[-200:])
    if not any(c in ending for c in COMMENT_CALL):
        yellow.append("النهاية: ماكو سؤال للتعليقات بآخر 200 كلمة. اختم بموقف واضح وسؤال محدد (\"... اكتبلي بالتعليقات\").")

    # 11. سهل اللسان (studio/hard-words.md): صاحب القناة يتعثر بهالكلمات
    for hard, easy in load_hard_words():
        rx = re.compile(rf"(?<![{AR}])[وفب]?{re.escape(hard)}(?![{AR}])")
        hits = [i for i, ln in enumerate(lines, 1) if rx.search(ln)]
        if hits:
            red.append(f"كلمة صعبة النطق \"{hard}\" بالأسطر {hits[:6]}: بدّلها بـ\"{easy}\".")
    merged = sorted(set(re.findall(rf"(?<![{AR}])هال[{AR}]{{2,}}", text)))
    if merged:
        yellow.append("كلمات ملصوقة بـ\"هال\" أصعب بالنطق، الأسهل \"هذا/هاي\": " + "، ".join(merged[:8]))

    # 12. وضوح المعنى (2026/11/9): جملة مقطّعة بفواصل، أو جملة مقحمة بالنص، أو كلمة معلّقة بآخرها
    for i, ln in enumerate(lines, 1):
        t = ln.strip()
        parts = [p for p in re.split(r"[،,]", t.rstrip(".؟!?:")) if p.strip()]
        if len(parts) >= 3 and len(parts[-1].split()) == 1 and not parts[-1].strip().startswith("و"):  # "، وابتسامة" قائمة عادية
            yellow.append(f"سطر {i}: كلمة معلّقة بآخر الجملة بعد فواصل، تأكد المعنى واضح: {t[:70]}")
        if re.search(r"،\s*(?:ويا|مع|وبـ|بـ)\s[^،]+،", t):
            yellow.append(f"سطر {i}: جملة مقحمة بنص الجملة، تأكد ما تكسر المعنى: {t[:70]}")
        for s in sentences(t):
            if len([p for p in re.split(r"[،,]", s) if p.strip()]) >= 6:
                yellow.append(f"سطر {i}: جملة بيها فواصل هواية، صعب يتتبع: {s.strip()[:70]}")
            if len(re.findall(rf"(?<![{AR}])بس(?![{AR}])", s)) >= 2:
                yellow.append(f"سطر {i}: \"بس\" مرتين بنفس الجملة (لكن/فقط) تلخبط السامع: {s.strip()[:70]}")

    # 13. كاشف اللهجة (CAMeL Tools، `scripts/dialect-check.py`): نسبة الفقرات العراقية، إذا المكتبة مثبتة
    import importlib.util
    if importlib.util.find_spec("camel_tools"):
        spec = importlib.util.spec_from_file_location("dc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dialect-check.py"))
        dc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dc)
        model = dc.load_model()
        if model is not None:
            res = dc.check(text, model, 3)
            share = sum(1 for r in res if r[2] == "عراقي") / max(1, len(res))
            other = [f"{r[0]} ({r[2]} {r[3]:.0%})" for r in res if r[2] != "عراقي" and r[3] >= 0.5]
            if other:  # تنبيه بس: الكاشف أقسى من ذوق صاحب القناة (سكربت بلاك روك نفسه يطلع بيه 5 فقرات)
                yellow.append("لهجة (الكاشف): فقرات طالعة غير عراقية بثقة، تبدي من الأسطر: " + "، ".join(other[:6]) + ". شيل الكلمة الغريبة وحط علامة عراقية بيضة.")
            if share < 0.4:
                yellow.append(f"لهجة (الكاشف): {share:.0%} بس من الفقرات عراقية (الهدف 40% أو أكثر)، والباقي محايد. ضيف علامات عراقية بيضة (هسه، چان، گال، اكو، شنو، هواية، شگد).")

    # 14. اللهجة للكلام بس (studio/style/policy.md القسم 8): ممنوع أمثلة وتشبيهات عراقية إلا إذا الموضوع عن العراق
    if "--iraq-ok" not in sys.argv:
        hits = sorted({w for w in IRAQ_REFS if word_re(w).search(text)})
        if hits:
            red.append("ربط بالعراق (مدن، أكلات، أماكن): " + "، ".join(hits[:8]) + ". اللهجة للكلام بس؛ إذا الموضوع نفسه عن العراق شغّل الفاحص بـ--iraq-ok.")

    # التقرير
    qs = text.count("؟") + text.count("?")
    print(f"📄 {path}")
    dur = f"{round(n * 60 / WORDS_PER_MIN)} ثانية" if reel else f"{round(n / WORDS_PER_MIN)} دقيقة"
    print(f"الكلمات: {n} | المدة: ~{dur} | الأسئلة: {qs} | بس: {bas} | وبعدين: {then}")
    print(f"\n🔴 مشاكل لازم تنصلح: {len(red)}")
    for r in red[:60]:
        print("  - " + r)
    print(f"\n🟡 تحذيرات: {len(yellow)}")
    for y in yellow[:60]:
        print("  - " + y)
    print("\n✅ جاهز" if not red else "\n❌ مو جاهز")
    if strict and red:
        sys.exit(2)


if __name__ == "__main__":
    main()
