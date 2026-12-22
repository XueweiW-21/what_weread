"""Read local WeRead Markdown. No index, cache or vault edits."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
import os
import re
import stat
import sys


@dataclass
class Entry:
    when: str
    kind: str
    chapter: str
    quote: str
    words: str
    line: int


def read(path):
    return path.read_text(encoding="utf-8-sig")


def field(text, key, default=""):
    # Only the single-line scalar subset used by the export and path config.
    m = re.search(rf"^{key}:[ \t]*(.*)$", text, re.M)
    return m[1].strip().strip("\"'") if m else default


def note_role(path):
    # Inspect only the beginning of a Markdown file during discovery.
    with path.open(encoding="utf-8-sig", errors="replace") as f:
        text = f.read(8192)
    header = text.split("\n---", 1)[0] if text.startswith("---\n") else ""
    if field(header, "category") in ("母题", "素材集") or field(header, "type") == "atomic-note":
        return "atomic_note_dir"
    if field(header, "type") == "reading-note":
        return "reading_note_dir"
    section = re.search(r"^#\s+(高亮划线|读书笔记|本书评论)\s*$", text, re.M)
    if (field(header, "doc_type") == "weread-highlights-reviews"
            or (field(header, "bookId") and (section or field(header, "finishedDate") or field(header, "readingStatus")))
            or (section and re.search(r"^>\s*📌", text, re.M) and "⏱" in text)):
        return "input_dir"
    if field(header, "book") or path.stem.endswith("》读书笔记"):
        return "reading_note_dir"
    return None


def discover(root):
    """Honor each configured role separately, falling back to evidence in the vault."""
    root = root.resolve()
    def local(path):
        return path.resolve().is_relative_to(root)

    config = next((read(root / n) for n in ("weread-reading-note.config.yaml",
                   ".weread-reading-note.yaml") if (root / n).is_file() and local(root / n)), "")
    roles = ("input_dir", "reading_note_dir", "atomic_note_dir")
    groups = {key: [] for key in roles}
    seen = {}

    def collect(folder, wanted):
        def allowed(path):
            return not (path.name.startswith(".") or path.is_symlink() or
                        getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)

        for base, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if allowed(Path(base) / d)]
            for name in files:
                path = Path(base) / name
                if path.suffix.lower() != ".md" or not allowed(path) or not path.is_file():
                    continue
                if path not in seen:
                    seen[path] = note_role(path)
                role = seen[path]
                if role in wanted:
                    groups[role].append(path)

    for key in roles:
        value = field(config, key)
        if value:
            folder = (root / value).resolve()
            if local(folder) and folder.is_dir():
                collect(folder, {key})
    missing = {key for key in roles if not groups[key]}
    if missing:
        collect(root, missing)
    return tuple(sorted(groups[key]) for key in roles)


def strip_id(text):
    return re.sub(r"\s*\^[\w-]+\s*$", "", text).strip()


def parse(text, warn):
    section = chapter = kind = ""
    block = []
    start = 0
    for n, line in enumerate(text.splitlines(), 1):
        heading = re.match(r"^(#+)\s+(.+)", line)
        pin = re.match(r"^>\s*📌\s*(.*)", line)
        stamp = re.match(r"^[ >\t-]*⏱\ufe0f?\s*(\d{4}-\d\d-\d\d(?: \d\d:\d\d:\d\d)?)", line)
        if heading or pin:
            if block:
                warn(f"L{start} 无有效时间，跳过")
                block = []
            if heading:
                level, title = len(heading[1]), heading[2].strip()
                if level == 1:
                    section, chapter, kind = title, "", ""
                elif section == "本书评论":
                    kind, start = "书评", n
                elif section == "读书笔记" and title.startswith("章节评论"):
                    kind, start = "章评", n
                elif not title.startswith("划线评论"):
                    chapter, kind = title, ""
            elif section in ("高亮划线", "读书笔记"):
                kind = "划线" if section == "高亮划线" else "批注"
                block, start = [pin[1]], n
            continue
        if not kind:
            continue
        if not stamp:
            if block or line.strip():
                block.append(line)
            continue
        raw = strip_id("\n".join(block))
        block = []
        event, kind = kind, ""
        try:
            datetime.fromisoformat(stamp[1])
        except ValueError:
            warn(f"L{n} 时间异常，跳过")
            continue
        quote = ""
        if event in ("划线", "批注"):
            parts = re.split(r"(?m)^[ \t>]*💭[ \t]*", raw, maxsplit=1)
            quote = strip_id(parts[0])
            quote = re.sub(r"^\[(.*)\]\(<?weread://.*?>?\)$", r"\1", quote, flags=re.S)
            # Inline comments beside highlights are mirrors of 划线评论.
            words = parts[1].strip() if len(parts) > 1 else ""
        else:
            words = re.sub(r"^-\s+", "", raw)
        if (event == "划线" and not quote) or (event != "划线" and not words):
            warn(f"L{start} {event}为空，跳过")
            continue
        yield Entry(stamp[1], event, chapter, quote, words, start)
    if block:
        warn(f"L{start} 无有效时间，跳过")


def cards_for_year(notes, cards, titles):
    organized = {}
    for path in notes:
        title = field(read(path).split("\n---", 1)[0], "book", path.stem.removeprefix("《").removesuffix("》读书笔记"))
        if title in titles:
            organized[path.stem] = title
    print(f"\n有整理笔记的书 {len(set(organized.values()))} 本。原子卡来源索引（需回原文核对年份）")
    for path in cards:
        header = read(path).split("\n---", 1)[0]
        sources = re.search(r"(?ms)^sources:(.*?)(?=^\S|\Z)", header)
        if not sources:
            continue
        links = re.findall(r"\[\[([^]|#]+)", sources[1])
        linked = sorted({organized[Path(s).stem] for s in links if Path(s).stem in organized})
        if linked:
            print(field(header, "category"), path.stem, " / ".join(linked), sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault", type=Path)
    parser.add_argument("year", type=int)
    parser.add_argument("--book", help="书名含有此字串")
    parser.add_argument("--find", help="搜索本人原话，多个字串用 | 分隔")
    parser.add_argument("--kind", choices=["划线", "批注", "章评", "书评"])
    parser.add_argument("--context", action="store_true", help="同时显示书中原文，纳入检索")
    parser.add_argument("--until", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    exports = args.vault.resolve()
    files, notes, cards = discover(exports)
    if not files:
        parser.error(f"未识别微信读书原始导出，请检查库路径或导出格式 {exports}")
    end = min(args.until, date(args.year, 12, 31)).isoformat()
    begin = f"{args.year:04}-01-01"
    if end < begin:
        parser.error("截止日期早于目标年份")
    counts = defaultdict(Counter)
    finished, ids = set(), set()
    results = []
    detail = args.book or args.kind or args.find or args.context
    terms = [s.casefold() for s in (args.find or "").split("|") if s]
    for path in files:
        text = read(path)
        header = text.split("\n---", 1)[0]
        title = field(header, "title", path.stem)
        if args.book and args.book not in title:
            continue

        def warn(message):
            print(f"注意 {path.name} {message}", file=sys.stderr)

        key = field(header, "bookId", str(path))
        if key in ids:
            warn("重复 bookId，跳过副本，请核对版本")
            continue
        ids.add(key)
        if begin <= field(header, "finishedDate")[:10] <= end:
            finished.add(key)
        entries = list(parse(text, warn))
        totals = Counter(e.kind for e in entries)
        for name, value in (("noteCount", totals["划线"]), ("reviewCount", len(entries)-totals["划线"])):
            declared = field(header, name)
            if declared.isdigit() and int(declared) != value:
                warn(f"{name} 标记 {declared}，实际解析 {value}")
        comments = {e.words for e in entries if e.kind == "批注"}
        for e in entries:
            if not begin <= e.when[:10] <= end:
                continue
            if e.kind == "划线" and e.words and e.words not in comments:
                warn(f"L{e.line} 仅划线区有附注，未独立计数，请核查")
            counts[title][e.kind] += 1
            if not detail or (args.kind and e.kind != args.kind):
                continue
            words = "" if e.kind == "划线" else e.words
            target = words + ("\n" + e.quote if args.context or args.kind == "划线" else "")
            if terms and not any(t in target.casefold() for t in terms):
                continue
            location = f"{path.relative_to(exports)} L{e.line}"
            lines = [f"{e.when}  {e.kind}  《{title}》 {e.chapter}  ({location})"]
            if e.quote and (args.context or e.kind == "划线"):
                lines.append("书中 | " + e.quote)
            if words:
                lines.append("本人 | " + words)
            results.append((e.when, "\n".join(lines)))
    if detail:
        for _, body in sorted(results):
            print(body)
        print(f"匹配 {len(results)} 条")
        return
    total = sum(counts.values(), Counter())
    print(f"{begin} 至 {end} · 本地导出 {len(ids)} 份 · 有记录 {len(counts)} 个书名 · 有完成日期 {len(finished)} 本")
    print("类别\t划线\t批注\t章评\t书评")
    for title, c in [("合计", total), *counts.items()]:
        print(title, *(c[k] for k in ("划线", "批注", "章评", "书评")), sep="\t")
    cards_for_year(notes, cards, counts)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
