"""Index local WeRead exports or normalized official records. Never writes the vault."""
import argparse
import base64
import calendar
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from year import discover, field, read, parse


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def load(path):
    return json.loads(read(path))


def warn(message):
    print(message, file=sys.stderr)


def day(value):
    if not value or value in ("null","undefined","None"):
        return ""
    return date.fromisoformat(value[:10]).isoformat()


def reading_seconds(value):
    """Parse a duration, never a date or a count of elapsed days."""
    if type(value) is int and value>=0:
        return value
    text=re.sub(r"\s+","",str(value or ""))
    units=re.fullmatch(r"(?:(\d+)(?:小时|时))?(?:(\d+)分(?:钟)?)?(?:(\d+)秒)?",text)
    if text and units:
        h,m,s=(int(n or 0) for n in units.groups())
        return 3600*h+60*m+s
    return None


def duration_text(seconds):
    h,rem=divmod(seconds,3600)
    m,s=divmod(rem,60)
    return "".join(f"{n} {unit}" for n,unit in ((h,"小时 "),(m,"分钟 "),(s,"秒")) if n).strip()


def vault(root, year):
    src = root.resolve()
    files, notes, cards = discover(src)
    print(f"识别到 {len(files)} 份原始导出，{len(notes)} 份整理笔记，{len(cards)} 张分类卡")
    raw = {"books": [], "entries": [], "daily": {}}
    sources = {}
    for p in files:
        s = read(p)
        h = s.split("\n---", 1)[0]
        key = field(h, "bookId") or sha256(str(p.relative_to(src)).encode()).hexdigest()[:12]
        if key in sources:
            raise ValueError(f"同一书籍有多份导出，请确认使用哪份：{sources[key]}、{p.relative_to(src)}")
        sources[key] = p.relative_to(src)
        raw["books"].append(dict(id=key, name=field(h, "title", p.stem),
            author=field(h, "author"), start=field(h, "readingDate"),
            lastRead=field(h, "lastReadDate"), readingTime=field(h, "readingTime"),
            finish=field(h, "finishedDate"), progress=field(h, "progress"), cover=field(h, "cover")))
        for e in parse(s, lambda msg: warn(f"{p.name} {msg}")):
            if e.quote:
                raw["entries"].append(dict(book=key, date=e.when, ch=e.chapter,
                    quote=e.quote, words=e.words if e.kind=="批注" else "",
                    source=f"{p.relative_to(src)} L{e.line}"))
    cache = root / ".weread-cache/daily-stats.json"
    if cache.is_file() and cache.resolve().is_relative_to(src):
        stats = load(cache)
        for m in range(12):
            k = f"{year}-{m}"
            if k not in stats.get("fetchedMonths", []):
                continue
            for i in range(1, calendar.monthrange(year,m+1)[1]+1):
                raw["daily"][f"{year}-{m+1:02}-{i:02}"] = stats["data"].get(f"{k}-{i}",0)
    return raw, cards


def norm(s):
    return re.sub(r"[\W_]", "", s)


def match_cards(cards, books, events):
    # A card is a search cue only. Keep pointers to dated original records.
    links = {"motifs": {}, "materials": {}}
    by_title = defaultdict(list)
    for k,e in events.items():
        by_title[books[e["book"]]["name"]].append((k,norm(e["quote"])))
    for f in cards or []:
        s = read(f)
        h = s.split("\n---", 1)[0]
        category = field(h,"category")
        if category not in ("母题","素材集"):
            continue
        ids, title = [], ""
        for line in s.splitlines():
            if line.startswith("#"):
                name = re.search(r"《(.+?)》",line)
                title = name[1] if name else ""
            if not line.startswith("> ") or line.startswith("> 💭"):
                continue
            inline = re.search(r"\[\[(?:[^\]]*/)?《(.+?)》读书笔记",line)
            q = norm(line.split("[[")[0])
            pool = by_title[inline[1] if inline else title]
            hits = [k for k,v in pool if v and q and
                    (q==v or (min(len(v),len(q))>=7 and (q in v or v in q)))]
            if not hits and len(q)>=18:
                hits = [k for k,v in pool if q[:16] in v]
            if len({events[k]["book"] for k in hits})==1:
                ids.extend(sorted(hits,key=lambda k:not events[k]["words"]))
        if ids:
            slot = "motifs" if category=="母题" else "materials"
            label = field(h,"facet",f.stem) if category=="素材集" else f.stem
            links[slot][label] = list(dict.fromkeys(links[slot].get(label, []) + ids))
    return links


def official_notes(raw):
    """Accept per-book pages from the official skill, unwrapped by the caller."""
    zone = timezone(timedelta(minutes=raw["utcOffsetMinutes"])) if "utcOffsetMinutes" in raw else None
    def instant(stamp):
        if isinstance(stamp,str) and not stamp.isdigit():
            return datetime.fromisoformat(stamp).isoformat()
        timestamp=int(stamp)
        return datetime.fromtimestamp(timestamp/1000 if timestamp>10**11 else timestamp,zone).isoformat()
    for page in raw.get("notes",[]):
        chapters={str(c["chapterUid"]):c.get("title","") for c in page.get("chapters",[])}
        book=str(page["bookId"])
        for r in page.get("updated",[]):
            if r.get("type",1)!=1 or not r.get("markText"):
                continue
            if str(r.get("bookId",book))!=book:
                raise ValueError("划线书目与分组不符")
            yield dict(book=book,date=instant(r["createTime"]),quote=r["markText"],
                       ch=chapters.get(str(r.get("chapterUid")),""),source=str(r.get("bookmarkId","")))
        for outer in page.get("reviews",[]):
            r=outer["review"]
            if not r.get("abstract") or not r.get("content"):
                continue
            if str(r.get("bookId",book))!=book:
                raise ValueError("批注书目与分组不符")
            yield dict(book=book,date=instant(r["createTime"]),quote=r["abstract"],words=r["content"],
                       ch=r.get("chapterName") or chapters.get(str(r.get("chapterUid")),""),
                       source=str(r.get("reviewId","")))


def rank_groups(links,events):
    """Count a passage once per book and category, preferring its annotated copy."""
    ranking={}
    for group,limit in (("motifs",3),("materials",2)):
        rows=[]
        for name,keys in links.get(group,{}).items():
            passages={}
            for key in keys:
                e=events[key]
                pair=e["book"],e["quote"]
                previous=passages.get(pair)
                if previous is None or (e["words"] and not events[previous]["words"]):
                    passages[pair]=key
            books=len({b for b,_ in passages})
            if not passages or (group=="motifs" and books<2):
                continue
            ids=list(passages.values())
            rows.append(dict(name=name,books=books,passages=len(ids),
                             annotated=sum(bool(events[k]["words"]) for k in ids),
                             first=min(events[k]["date"] for k in keys),ids=ids))
        def order(r):
            primary=("books","passages","annotated") if group=="motifs" else ("passages","annotated","books")
            return (*(-r[k] for k in primary),r["first"],r["name"])
        rows.sort(key=order)
        for i,r in enumerate(rows):
            r["selected"]=i<limit
        ranking[group]=rows
    return ranking


def save_ranking(out,links,events):
    ranking=rank_groups(links,events)
    save(out/"ranking.json",ranking)
    for group,rows in ranking.items():
        for r in rows:
            if r["selected"]:
                print(f'{group} {r["name"]} · {r["books"]} 本 · {r["passages"]} 段 · {r["annotated"]} 段有批注')


def rank(args):
    save_ranking(args.input,load(args.candidates),load(args.input/"index.json")["events"])


def scan(args):
    end = min(args.until, date(args.year,12,31)).isoformat()
    start = f"{args.year}-01-01"
    if end<start:
        raise ValueError("截止日期早于目标年")
    raw,cards = vault(args.input,args.year) if args.input.is_dir() else (load(args.input),None)
    books, events = {}, {}
    for b in raw["books"]:
        key=str(b["id"])
        if key in books or not b["name"]:
            raise ValueError(f"书目缺名或 ID 重复 {key}")
        progress=re.fullmatch(r"(\d+(?:\.\d+)?)\s*%",str(b.get("progress","")).strip())
        unfinished=(b.get("finished") is False or
                    (b.get("finished") is None and progress is not None and float(progress[1])<100))
        first=day(b.get("start"))
        last=day(b.get("lastRead"))
        cumulative=reading_seconds(b.get("readingTime"))
        measured=None
        if raw.get("until")==end and str(raw.get("year"))==str(args.year):
            measured=reading_seconds(b.get("periodSeconds"))
        if measured is None and start<=first<=last<=end:
            measured=cumulative
        books[key]=dict(name=b["name"], author=b.get("author",""),cover=b.get("cover",""),
                        periodSeconds=measured,totalSeconds=cumulative,
                        unfinished=unfinished,
                        start=first,finish=day(b.get("finish")))
    if not books:
        raise ValueError("未识别书目，请检查库根目录、微信读书原始导出格式或输入 JSON")
    for e in [*raw.get("entries",[]),*official_notes(raw)]:
        t=day(e["date"])
        if not start<=t<=end or not e.get("quote"):
            continue
        k=str(e["book"])
        if k not in books:
            raise ValueError(f"找不到书目 {k}")
        event=dict(book=k,date=t,ch=e.get("ch") or "",quote=e["quote"],words=e.get("words") or "")
        uid=sha256(json.dumps([event,e["date"]],sort_keys=True).encode()).hexdigest()[:12]
        events[uid]={**event,"source":e.get("source","")}
    used={r["book"] for r in events.values()}
    books={k:b for k,b in books.items() if k in used or start<=b["finish"]<=end}
    if not books:
        raise ValueError("指定时段没有读完记录、划线或划线评")
    daily={day(k):v for k,v in raw.get("daily",{}).items() if start<=day(k)<=end}
    if any(not isinstance(v,int) or v<0 for v in daily.values()):
        raise ValueError("每日时长须为非负整数秒")
    totals=raw.get("totals",{}) if raw.get("until")==end and str(raw.get("year"))==str(args.year) else {}
    if raw.get("totals") and not totals:
        warn("汇总区间不对应，忽略 totals")
    links=match_cards(cards,books,events)
    index=dict(year=args.year,until=end,books=books,events=events,daily=daily,totals=totals)
    if not events:
        warn("没有可核实的划线，省略母题和素材。")
    else:
        if not links["motifs"]:
            warn("未匹配母题。请核对已有标签，或从年度原始记录中归纳跨书母题。")
        if not links["materials"]:
            warn("未匹配素材集。先核对已有分类，缺少时按选稿指南临时归类，再运行 rank。")
    plan=dict(motifs={name:ids for name,ids in links["motifs"].items()
                      if len({events[k]["book"] for k in ids})>=2},
              showCollage=False,features=[],materials={},aliases={})
    args.out.mkdir(parents=True,exist_ok=True)
    save(args.out/"index.json",index)
    save(args.out/"candidates.json",links)
    save_ranking(args.out,links,events)
    save(args.out/"draft.json",plan)
    print(f'{len(books)} 本，{len(events)} 条记录，{len(plan["motifs"])} 个跨书母题，{len(links["materials"])} 类素材')


def picture(path):
    data=path.read_bytes()
    for prefix,fmt in [(b"\x89PNG","png"),(b"\xff\xd8","jpeg"),(b"RIFF","webp")]:
        if data.startswith(prefix):
            return "data:image/"+fmt+";base64,"+base64.b64encode(data).decode()
    raise ValueError(f"封面格式不支持 {path.name}")


def literary_awards(index, motifs, material_groups, by_id, shelf):
    """Use full-year evidence, not just excerpts picked for the feature pages."""
    events=index["events"]
    library=index["books"]
    motif_count=Counter(i for ids in motifs.values() for i in set(ids))
    passages={(events[k]["book"],events[k]["quote"]) for keys in material_groups.values()
              for k in keys if k in events}
    material_count=Counter(by_id[k] for k,_ in passages)
    comments=Counter(by_id[e["book"]] for e in events.values() if e["words"])
    lines=Counter(by_id[e["book"]] for e in events.values() if not e["words"])
    awards=[]
    def prize(label, scores, explain):
        if not scores:
            return
        best=max(scores.values())
        winners=sorted(i for i,v in scores.items() if v==best)
        winner=winners[0]
        awards.append(dict(book=winner,label=label,reason=explain(winner),tied=len(winners)))
    prize("母题矿场奖",motif_count,lambda i:f"关联 {motif_count[i]} 个母题")
    prize("素材供应商奖",material_count,lambda i:f"收录 {material_count[i]} 段素材")
    prize("话痨奖",comments,lambda i:f"{comments[i]} 条划线评")
    quiet={i:(-comments[i]/n,n) for i,n in lines.items() if n>=5 and comments[i]<n}
    prize("惜字如金奖",quiet,lambda i:f"{lines[i]} 条划线 · {comments[i]} 条划线评")
    durations={by_id[k]:library[k]["periodSeconds"] for k in shelf
               if library[k].get("periodSeconds") is not None}
    best=max(durations.values(),default=0)
    # A cross-year total is only an upper bound. It cannot win or be
    # ignored if it could change the result.
    unknown=[library[k].get("totalSeconds") for k in shelf if by_id[k] not in durations]
    if best>0 and all(bound is not None and bound<best for bound in unknown):
        prize("最长情奖",durations,lambda i:f"阅读 {duration_text(durations[i])}")
    elif shelf:
        warn("单书时长不足以确定本年读完书目中阅读最久的一本，最长情奖留缺")
    return awards


def build(args):
    index=load(args.input/"index.json")
    plan=load(args.plan)
    events=index["events"]
    year,end=index["year"],index["until"]
    begin=f"{year}-01-01"
    def refs(keys):
        if not isinstance(keys,list) or not keys or not all(k in events for k in keys):
            raise ValueError(f"请选择原始记录编号 {keys}")
        return list(dict.fromkeys(keys))
    by_id={k:i for i,k in enumerate(index["books"])}
    shelf=[k for k,b in index["books"].items() if begin<=b["finish"]<=end]
    motifs={}
    needed=set(shelf)
    for name,keys in plan["motifs"].items():
        ids=list(dict.fromkeys(events[k]["book"] for k in refs(keys)))
        if len(ids)<2:
            raise ValueError(f"{name} 需要至少两本书")
        motifs[name]=[by_id[k] for k in ids]
        needed.update(ids)
    def section(keys):
        out=[]
        for k in refs(keys):
            e=events[k]
            needed.add(e["book"])
            out.append(dict(book=by_id[e["book"]], **{f:e[f] for f in ("date","ch","quote","words")}))
        return sorted(out,key=lambda e:e["date"])
    features=[]
    for item in plan.get("features",[]):
        name=item["name"]
        keys=refs(item["ids"])
        if not set(keys)<=set(plan["motifs"][name]) or len({events[k]["book"] for k in keys})<2:
            raise ValueError(f"{name} 特写须使用该母题至少两本书的原始记录")
        q=item.get("epigraph",{})
        if q and not all(q.get(f) for f in ("text","credit","original","source")):
            raise ValueError("题词缺少出处、原文或署名，请核实或省略")
        features.append(dict(name=name,rows=section(keys),title=item.get("title",""),
                             text=q.get("text",""),credit=q.get("credit","")))
    materials=[dict(name=n,rows=section(keys)) for n,keys in plan.get("materials",{}).items()]
    ranking=args.input/"ranking.json"
    groups=({r["name"]:r["ids"] for r in load(ranking)["materials"]} if ranking.exists() else {})
    for name,keys in plan.get("materials",{}).items():
        groups.setdefault(name,[]).extend(keys)
    awards=literary_awards(index,motifs,groups,by_id,shelf)
    winners={a["book"] for a in awards}
    needed.update(k for k,i in by_id.items() if i in winners)
    public=[]
    for k,b in index["books"].items():
        if k not in needed:
            continue
        image=""
        if args.covers and re.fullmatch(r"[\w-]+",k):
            for suffix in (".jpg",".jpeg",".png",".webp"):
                path=args.covers/(k+suffix)
                if path.is_file():
                    image=picture(path)
                    break
        public.append(dict(id=by_id[k],name=plan.get("aliases",{}).get(k,b["name"]),
                        author=b["author"],start=b["start"] if b["start"]<=end else "",
                        finish=b["finish"] if b["finish"]<=end else "",
                        unfinished=b["finish"]>end or b.get("unfinished",False),image=image))
    if not public:
        raise ValueError("没有可展示的内容，请选取素材或母题")
    counts=Counter("comments" if r["words"] else "lines" for r in events.values())
    show_collage=plan.get("showCollage",False) is True and bool(motifs)
    data=dict(year=year,until=end,books=public,daily=index["daily"],totals=index["totals"],showCollage=show_collage,
              counts=counts,motifs=motifs,features=features,materials=materials,awards=awards)
    root=Path(__file__).resolve().parent.parent/"assets"
    images=["mast","art","janus","trophy"]
    if show_collage or any(f["name"]=="凝视" for f in features):
        images.append("eye")
    data["art"]={n:picture(root/(n+".png")) for n in images}
    payload=json.dumps(data,ensure_ascii=False).replace("<",r"\u003c")
    html=read(root/"report.html").replace("/*CSS*/",read(root/"press.css"))
    html=html.replace("/*JS*/",read(root/"press.js")).replace("/*DATA*/",payload)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(html,encoding="utf-8")
    print(args.out, "书封",sum(bool(b["image"]) for b in public),"/",len(public))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(required=True)
    scanp=subs.add_parser("scan")
    scanp.add_argument("input",type=Path)
    scanp.add_argument("year",type=int)
    scanp.add_argument("out",type=Path)
    scanp.add_argument("--until",type=date.fromisoformat,default=date.today())
    scanp.set_defaults(func=scan)
    rankp=subs.add_parser("rank")
    rankp.add_argument("input",type=Path)
    rankp.add_argument("candidates",type=Path)
    rankp.set_defaults(func=rank)
    render=subs.add_parser("build")
    for k in ("input","plan","out"):
        render.add_argument(k,type=Path)
    render.add_argument("--covers",type=Path)
    render.set_defaults(func=build)
    args=p.parse_args()
    args.func(args)


if __name__=="__main__":
    main()
