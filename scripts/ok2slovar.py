#!/usr/bin/env python3
"""Правки ударений Ока со страницы прослушки -> словарь. Запускать при КАЖДОМ сборе отметок.

    python3 scripts/ok2slovar.py отметки.json [data.json]
    # отметки = вывод collect.py --json; data.json страницы даёт текст строки (сценарий)

1. Каждая отметка ✗ с комментарием навсегда пишется в otmetki-oka.jsonl
   (страница хранит только последнюю отметку строки; новая версия ролика её стирает).
2. Слова, где Ок выделил ударную гласную заглавной («армянИном»), попадают в slovar.json:
   новое слово добавляется, у известного с другим ударением ударение исправляется
   (Ок главнее), а голос_v2 помечается ненадёжным: запись не сработала.
3. Слова, которых нет в тексте строки (Ок записал на слух, «пахарОнена»), печатаются
   отдельно: их вносит человек.
Код выхода 1, если что-то новое пришло: значит, голоса с этими словами надо чинить.
"""
import json, re, sys, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK = "́"
VOW = "АЕЁИОУЫЭЮЯ"
WORD = re.compile(r"[А-ЯЁа-яё][а-яё]*[" + VOW + r"][а-яё-]*|[" + VOW + r"][а-яё]*[" + VOW + r"][а-яё-]*")


def udarnoe(w):
    """«армянИном» -> («армянином», «армяни́ном»); первая заглавная буква слова не считается."""
    if w.isupper():
        return None
    tail = [i for i, c in enumerate(w) if c in VOW and i > 0]
    if len(tail) != 1:
        return None
    i = tail[0]
    low = w.lower()
    return low, low[: i + 1] + MARK + low[i + 1:]


def main(path, data=None):
    d = json.load(open(path))
    marks = d if isinstance(d, list) else d.get("items", d.get("marks", []))
    texts = {}
    if data:
        dd = json.load(open(data))
        texts = {x["id"]: x.get("text", "") for x in (dd if isinstance(dd, list) else dd.get("items", []))}
    sp = ROOT / "slovar.json"
    D = json.loads(sp.read_text(encoding="utf-8"))
    S = D["слова"]
    log = ROOT / "otmetki-oka.jsonl"
    seen = {(j["id"], j["at"]) for j in map(json.loads, log.read_text(encoding="utf-8").splitlines())} if log.exists() else set()
    nov, ispr, ruchn, omo = [], [], [], []
    with log.open("a", encoding="utf-8") as L:
        for m in marks:
            c = (m.get("c") or "").strip()
            if m.get("s") != "bad" or not c or (m["id"], m.get("at")) in seen:
                continue
            L.write(json.dumps({"id": m["id"], "at": m.get("at"), "title": m.get("title", ""), "c": c}, ensure_ascii=False) + "\n")
            text = (m.get("text") or texts.get(m["id"]) or "").lower().replace(MARK, "")
            day = (m.get("at") or "")[:10]
            for w in WORD.findall(c):
                r = udarnoe(w)
                if not r:
                    continue
                key, u = r
                src = f"Ок {day}, {m['id']}: «{w}»"
                if key in S:
                    if "омограф" in S[key].get("заметка", ""):
                        omo.append(f"{w} ({m['id']})")
                        continue
                    if S[key]["ударение"] != u:
                        S[key]["ударение"] = u
                        S[key]["источник"] = src + " (ударение исправлено по Оку)"
                        ispr.append(key)
                    if S[key].get("голос_v2") is not None:
                        S[key]["надёжно_v2"] = False
                        S[key]["брак_v2"] = src
                    continue
                if key not in text:
                    ruchn.append(f"{w} ({m['id']})")
                    continue
                S[key] = {"ударение": u, "источник": src, "добавлено": day or datetime.date.today().isoformat(),
                          "голос_v2": None, "заметка_v2": "запись для прежней модели не проверена"}
                nov.append(key)
    sp.write_text(json.dumps(D, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("новые слова:", ", ".join(nov) or "нет")
    print("ударение исправлено:", ", ".join(ispr) or "нет")
    print("внести вручную (нет в тексте строки):", ", ".join(ruchn) or "нет")
    print("омограф, словарь не трогаю, правка только в этом ролике:", ", ".join(omo) or "нет")
    return 1 if (nov or ispr or ruchn or omo) else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:3]))
