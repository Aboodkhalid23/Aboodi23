#!/usr/bin/env python3
"""كاشف اللهجة سطر سطر: يگول كل سطر بالسكربت عراقي لو شامي لو مصري لو خليجي لو فصحى.

يستعمل نموذج "dialectid-model26" من مكتبة CAMeL Tools (جامعة نيويورك أبوظبي، مفتوحة المصدر)،
مدرّب على 25 مدينة عربية ويا الفصحى، منها بغداد والبصرة والموصل. يشتغل بالجهاز بدون إنترنت.

الاستخدام:
    python3 scripts/dialect-check.py <ملف السكربت>          # كل 3 أسطر سوه (أدق): الفقرات الي مو عراقية + النسبة
    python3 scripts/dialect-check.py <الملف> --lines        # سطر سطر
    python3 scripts/dialect-check.py <الملف> --all          # كل الفقرات ويا لهجتها

كل فقرة تطلع وحدة من ثلاث: عراقية، أو محايدة (الكاشف مو متأكد، أقل من 50%)، أو غير عراقية (متأكد 50% أو أكثر).
الهدف: صفر فقرات غير عراقية، و40% أو أكثر عراقية. الفقرة المحايدة (بلا علامات عراقية) يحس بيها السامع
"عربي عام" مو عراقي. الحل: علامات عراقية بيضة (هسه، چان، گال، اكو، شنو، هواية، دا، شگد)، مو كلمات ضيقة.

التثبيت (مرة وحدة بكل حاوية جديدة، تقريباً 3 دقايق):
    pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install camel-tools
    mkdir -p ~/camel_data && CAMELTOOLS_DATA=~/camel_data camel_data -i dialectid-model26

حدوده: ما يمسك الخلط داخل الجملة الواحدة، والجملة المحايدة (بلا علامات لهجة) يخمّن لها.
لهذا يشتغل ويا فاحص الكلمات بـ`script-check.py` (قاموس `studio/style/iraqi-white.md`)، مو بداله.
"""
import os
import re
import sys

NAMES = {
    "Iraq": "عراقي", "Modern Standard Arabic": "فصحى", "Egypt": "مصري", "Sudan": "سوداني",
    "Palestine": "شامي", "Jordan": "شامي", "Syria": "شامي", "Lebanon": "شامي",
    "Saudi Arabia": "خليجي", "Qatar": "خليجي", "Oman": "خليجي", "Yemen": "يمني",
    "Libya": "مغاربي", "Tunisia": "مغاربي", "Algeria": "مغاربي", "Morocco": "مغاربي",
}
SKIP = re.compile(r"^(العنوان|الهوك|السكربت|هوك بديل)\b")


def load_model():
    os.environ.setdefault("CAMELTOOLS_DATA", os.path.expanduser("~/camel_data"))
    try:
        import warnings
        warnings.filterwarnings("ignore")
        from camel_tools.dialectid import DIDModel26
        return DIDModel26.pretrained()
    except Exception:
        return None


def script_lines(text):
    for i, ln in enumerate(text.splitlines(), 1):
        t = ln.strip()
        if t and not SKIP.match(t) and len(re.findall(r"[ء-ي]+", t)) >= 4:
            yield i, t


def check(text, model, window=3):
    """يرجّع قائمة (أول سطر، النص، اللهجة، النسبة) لكل فقرة من `window` أسطر (1 = سطر سطر)."""
    rows = list(script_lines(text))
    if not rows:
        return []
    groups = [rows[k:k + window] for k in range(0, len(rows), window)]
    preds = model.predict([" ".join(t for _, t in g) for g in groups], "country")
    out = []
    for g, p in zip(groups, preds):
        top, score = max(p.scores.items(), key=lambda kv: kv[1])
        out.append((g[0][0], " / ".join(t for _, t in g), NAMES.get(top, top), score))
    return out


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(1)
    model = load_model()
    if model is None:
        print("كاشف اللهجة مو مثبت بهالحاوية. أوامر التثبيت بأول هذا الملف.")
        sys.exit(1)
    window = 1 if "--lines" in sys.argv else 3
    res = check(open(sys.argv[1], encoding="utf-8").read(), model, window)
    iraqi = sum(1 for r in res if r[2] == "عراقي")
    other = [r for r in res if r[2] != "عراقي" and r[3] >= 0.5]
    for i, t, d, s in res:
        if "--all" in sys.argv or (d != "عراقي" and s >= 0.5):
            print(f"من سطر {i}: {d} {s:.0%} | {t[:90]}")
    unit = "الأسطر" if window == 1 else "الفقرات"
    print(f"\n{unit}: {len(res)} | عراقية {iraqi} ({iraqi / max(1, len(res)):.0%}) | غير عراقية بثقة {len(other)} | محايدة {len(res) - iraqi - len(other)}")
    print("الهدف: صفر غير عراقية، و40% أو أكثر عراقية.")


if __name__ == "__main__":
    main()
