"""用主站的数据和共享组件同步连续版：python3 tools/sync.py [--check]。"""
from pathlib import Path
from html import escape as e
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</script", "<\\/script")


def constant(source, name):
    return json.JSONDecoder().raw_decode(source.split("const " + name + " = ", 1)[1])[0]


def section(text, start, end, value):
    a = text.index(start) + len(start)
    b = text.index(end, a)
    return text[:a] + "\n" + value.strip() + "\n" + text[b:]


def module(m, data):
    mid, title = m["id"], e(m["title"])
    parts = [f'<section class="mod" id="{mid}"><header class="mod-h">',
             f'<div class="mod-no">{title}</div><h2>{e(m["sub"])}</h2>',
             f'<p class="intro">{e(m["intro"])}</p></header>']
    nav, tests = [], []
    count = 0
    for sec in m["sections"]:
        nav.append(f'<li class="smod-chapter">{e(sec["title"])}</li>')
        count += len(sec["kps"])
        parts.append(f'<h2 class="sectionName">{e(sec["title"])}</h2>')
        for kid in sec["kps"]:
            k = data["kps"][kid]
            nav.append(f'<li><a href="#{kid}" data-nav="{kid}">{e(k["title"])}<span class="nav-star" data-ns="{kid}"></span></a></li>')
            parts.extend([
                f'<article class="kp" id="{kid}" data-kp="{kid}">',
                f'<div class="kp-h"><h3>{e(k["title"])}</h3><div class="kp-meta">',
                f'<button class="star" data-star="{kid}" title="标为我的重点" aria-label="标为我的重点">☆</button></div></div>',
                f'<div class="kp-body" data-kpbody="{kid}">{k["html"]}</div></article>'
            ])
        items = [f'<li class="ex-item"><p class="ex-q">{e(t["q"])}</p>'
                 f'<details><summary>参考答案要点</summary><div class="ex-a">{e(t["a"])}</div>'
                 f'</details></li>'
                 for t in data["tests"][mid + "/" + sec["id"]]]
        tests.append(f'<h4>{e(sec["title"])}</h4><ol class="ex-list">' + "\n".join(items) + '</ol>')
    side = (f'<div class="smod" data-smod="{mid}"><div class="smod-h" data-toggle="{mid}">'
            f'<span class="smod-t">{title}</span><span class="smod-c">{count}</span></div>'
            '<ul class="smod-l">' + "\n".join(nav) + '</ul></div>')
    parts.extend([f'<div class="testbox" id="test-{mid}"><h3 class="test-h">自测题 · {title}</h3>',
                  f'<p class="test-tip"><a class="test-back" href="#{mid}">↑ 回到本模块</a></p>',
                  *tests, '</div></section>'])
    return side, "\n".join(parts)


def check_data(data, source):
    all_ids = set(data["kps"])
    seq, sections = [], []
    for m in data["modules"]:
        for sec in m["sections"]:
            key = m["id"] + "/" + sec["id"]
            sections.append(key)
            for kid in sec["kps"]:
                seq.append(dict(t="kp", id=kid))
                k, sl = data["kps"][kid], data["slim"][kid]
                assert k["id"] == kid and k["sec"] == key
                assert k["title"] and sl["k"] and sl["easy"]
                assert 'class="plain"' in k["html"] and k["html"].count('class="q q-ex"') >= 2
                assert len(sl["d"]) == k["html"].count('class="q q-def"') > 0
                assert all(sl["d"]) and "<cite" not in k["html"] and "q-tag" not in k["html"]
            seq.append(dict(t="test", id=key))
            tests = data["tests"][key]
            assert tests and all(t["q"] and t["a"] for t in tests)
            assert len({re.sub(r"^\(\d+\)\s*", "", t["q"]) for t in tests}) == len(tests)
    assert len({x["id"] for x in seq}) == len(seq)
    chapters = [sec["title"].split("　")[0] for m in data["modules"] for sec in m["sections"]]
    assert chapters == ["第" + n + "章" for n in "一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五 十六".split()]
    assert len({t.get("key") or sec + "|" + re.sub(r"^\(\d+\)\s*", "", t["q"])
                for sec, rows in data["tests"].items() for t in rows}) == sum(map(len, data["tests"].values()))
    assert seq == data["seq"] and set(sections) == set(data["tests"])
    assert {it["id"] for it in seq if it["t"] == "kp"} == set(data["slim"]) == all_ids
    assert len(seq) == len(all_ids) + len(sections)
    assert set(data["pairs"]) <= all_ids and set(data["rel"]) <= all_ids
    assert all(set(val) <= all_ids for val in data["rel"].values())
    assert len(data["outline"]) == 46 and len(data["weeks"]) == 16
    assert len(data["unitTest"]) == 38 and len(data["thinking"]) == 4
    for sec, question in data["unitTest"] + data["thinking"]:
        assert any(row["q"] == question for row in data["tests"][sec])
    for key in ("outline", "weeks", "practice"):
        assert all(all(row) and set(row[-1]) <= all_ids for row in data[key])
    assert len(data["practice"]) == 40
    topics = constant(source, "EXAM")
    seen = {g["id"] for g in topics}
    assert len(seen) == len(topics)
    for g in topics:
        assert all(g[k] for k in ("items","frame","steps","title","trap","fix"))
        for task in g["items"]:
            assert task["id"] not in seen and task["refs"] and set(task["refs"]) <= all_ids
            assert all(task[k] for k in ("name","task","answer","why"))
            seen.add(task["id"])
            if "choices" in task:
                assert 0 <= task["correct"] < len(task["choices"])
                assert task["choices"][task["correct"]] == task["answer"]
            else:
                assert task["checks"] and all(task["checks"]) and task["hint"]

    for name, field, size in (("GUESS", "q", 20), ("FIX_POOL", "id", 26)):
        pool = constant(source, name)
        assert len({q[field] for q in pool}) == len(pool) == size
        assert all(q["why"] and q["ref"] in all_ids for q in pool)
    assert len(set(data["pairs"].values())) == len(data["pairs"]) >= 5
    for q in constant(source, "GUESS"):
        assert len(set(q["o"])) == 4 and q["a"] in q["o"] and q["ref"] in all_ids
    for q in constant(source, "FIX_POOL"):
        assert q["a"] in ("b", "n", "g") and q["ref"] in all_ids


def build(source, template):
    data = constant(source, "DATA")
    check_data(data, source)
    nav, parts = zip(*(module(m, data) for m in data["modules"]))
    search = []
    for item in data["seq"]:
        if item["t"] == "kp":
            k = data["kps"][item["id"]]
            search.append(dict(i=k["id"], t=k["title"], aliases=k["aliases"],
                               x=" ".join(k[a] for a in ("title", "plain"))))
    summary = (f'<p><b>考核：</b>笔试闭卷，期末占总评 60%。'
               f'{len(data["modules"])} 个模块 · {len(search)} 个知识点 · '
               f'{sum(map(len,data["tests"].values()))} 道自测 · {len(data["practice"])} 道闭卷练习。</p>')
    for label, value in [("summary",summary), ("nav","\n".join(nav)), ("modules","\n".join(parts))]:
        template = section(template, f"<!-- {label} -->", f"<!-- /{label} -->", value)
    for name in ["storage","markers","workbook","learning-style"]:
        start, end = f"/* BEGIN {name} */", f"/* END {name} */"
        template = section(template, start, end, source.split(start,1)[1].split(end,1)[0])
    payload = (f'const SEARCH = {compact(search)};\nconst LEGACY = {compact(data["legacyRanges"])};\n'
               f'const TASKS = {compact(data["practice"])};')
    return section(template, "/* BEGIN payload */", "/* END payload */", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查结构和两版是否同步")
    args = parser.parse_args()
    target = ROOT / "continuous.html"
    old = target.read_text(encoding="utf-8")
    result = build((ROOT / "index.html").read_text(encoding="utf-8"), old)
    if args.check and old != result:
        raise SystemExit("两版不一致。请运行 python3 tools/sync.py 后复核。")
    if old != result:
        target.write_text(result, encoding="utf-8")
    print("结构检查通过，连续版已同步。")
