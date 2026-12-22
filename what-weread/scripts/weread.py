"""Read a personal WeRead year via Tencent's Agent API. Standard library only."""
import argparse
from datetime import date, datetime, timedelta
import http.client
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

from annual import official_notes, save, scan, warn

VERSION = "1.0.7"
READ_ONLY = {"/readdata/detail", "/user/notebooks", "/book/info", "/book/readinfo",
             "/book/bookmarklist", "/review/list/mine"}
COVER_HOSTS = {"cdn.weread.qq.com", "wfqqreader-1252317822.image.myqcloud.com"}
SETUP = ("请到 https://weread.qq.com/r/weread-skills 获取微信读书 API Key，"
         "在运行环境中设置 WEREAD_API_KEY。不要将密钥发送到对话里。")


class FetchError(Exception):
    """Safe to display. Never include server text, headers or personal records."""


def request(host, path, limit, body=None, headers=None):
    # Fixed endpoints only. Do not follow redirects with an Authorization header.
    connection = http.client.HTTPSConnection(host, timeout=30)
    try:
        connection.request("POST" if body else "GET", path, body, headers or {})
        response = connection.getresponse()
        if response.status != 200:
            return response.status, b""
        data = response.read(limit+1)
        if len(data) > limit:
            raise FetchError("响应过大，已停止读取。")
        return response.status, data
    finally:
        connection.close()


class Gateway:
    def __init__(self, key=None):
        self.key = (os.environ.get("WEREAD_API_KEY", "") if key is None else key).strip()
        if not re.fullmatch(r"wrk-[!-~]+", self.key):
            raise FetchError(SETUP)
        self.upgrade = False

    def __call__(self, api, **params):
        if api not in READ_ONLY:
            raise FetchError("只允许读取个人阅读记录。")
        body = json.dumps(dict(api_name=api, skill_version=VERSION, **params)).encode()
        headers = {"Authorization": "Bearer "+self.key, "Content-Type": "application/json"}
        for delay in (0, 1, 3):
            if delay:
                time.sleep(delay)
            try:
                status, data = request("i.weread.qq.com", "/api/agent/gateway", 32*1024**2,
                                       body, headers)
            except (OSError, http.client.HTTPException):
                status = 0
            if status not in (0, 429, 500, 502, 503, 504):
                break
        if status in (401, 403):
            raise FetchError("微信读书授权失败。" + SETUP)
        if status != 200:
            raise FetchError(f"{api} 请求失败（HTTP {status}），请检查网络或稍后再试。"
                             if status else "无法连接微信读书，请检查联网权限。")
        try:
            obj = json.loads(data)
        except ValueError:
            raise FetchError("微信读书返回了无法解析的响应。") from None
        if not isinstance(obj, dict) or self.key in json.dumps(obj, ensure_ascii=False):
            raise FetchError("微信读书返回异常，已停止。")
        self.upgrade |= bool(obj.get("upgrade_info"))
        if obj.get("errcode", 0) not in (0, "0") or obj.get("error"):
            code = str(obj.get("errcode", ""))
            code = code if re.fullmatch(r"-?\d{1,12}", code) else "未知"
            raise FetchError(f"{api} 读取失败（错误码 {code}），请检查授权或接口版本。")
        payload = obj["data"] if isinstance(obj.get("data"), dict) else obj
        if payload.get("errcode", 0) not in (0, "0"):
            raise FetchError(f"{api} 未能读取数据，请检查授权或接口版本。")
        return payload


def pages(api, book=None):
    # The two endpoints have different cursor fields and book ID spellings.
    params = {"count": 20}
    endpoint, field = "/user/notebooks", "books"
    if book is not None:
        endpoint, field = "/review/list/mine", "reviews"
        params.update(bookid=book, synckey=0)
    seen = {0}
    while True:
        page = api(endpoint, **params)
        rows = page.get(field) or []
        if not isinstance(rows, list) or (field not in page and "hasMore" not in page
                                         and not ({"totalBookCount","totalCount"} & page.keys())):
            raise FetchError(f"{endpoint} 未返回预期的列表。")
        yield from rows
        if page.get("hasMore", 0) in (0, "0", False):
            break
        cursor = page.get("synckey") if book is not None else (rows[-1].get("sort") if rows else None)
        if not rows or cursor is None or int(cursor) in seen:
            raise FetchError(f"{endpoint} 分页游标未更新，未将部分结果当作完整报告。")
        seen.add(int(cursor))
        params["synckey" if book is not None else "lastSort"] = int(cursor)


def stamp(value):
    n = int(value)
    return n/1000 if n > 10**11 else n


def local_day(value):
    return datetime.fromtimestamp(stamp(value)).date().isoformat() if value else ""


def seconds(value):
    return type(value) is int and value >= 0


def calendar_data(api, summary, year, end):
    # A server midnight may fall on the previous day on the reader's machine.
    daily = {}
    def add(buckets, response, first):
        base = response.get("baseTime")
        for k, value in buckets.items():
            day = local_day(k)
            if base:
                offset = (stamp(k)-stamp(base))/86400
                day = (first + timedelta(days=round(offset))).isoformat()
            if f"{year}-01-01" <= day <= end.isoformat() and seconds(value):
                daily[day] = value

    first = date(year, 1, 1)
    add(summary.get("dailyReadTimes") or {}, summary, first)
    if not daily:
        for month in range(1, end.month+1):
            period = api("/readdata/detail", mode="monthly",
                         baseTime=int(datetime(year, month, 1, 12).timestamp()))
            add(period.get("dailyReadTimes") or period.get("readTimes") or {},
                period, date(year, month, 1))
    totals = {}
    if end == min(date.today(), date(year,12,31)):
        for key, name in (("totalReadTime", "seconds"), ("readDays", "days")):
            if seconds(summary.get(key)):
                totals[name] = summary[key]
    return daily, totals


def book_record(key, info, details, begin, end):
    detail = details.get("readDetail") or {}
    book = dict(id=key, name=info["title"], author=info.get("author") or "",
                cover=info.get("cover") or "",
                start=local_day(details.get("readingBookDate") or detail.get("beginReadingDate")),
                lastRead=local_day(detail.get("lastReadingDate")),
                finish=local_day(details.get("finishedDate")),
                readingTime=details.get("readingTime", detail.get("totalReadingTime")))
    progress = details.get("readingProgress")
    if not book["finish"] and type(progress) in (int,float) and 0 <= progress < 100:
        book["finished"] = False
    days = detail.get("data")
    if details.get("showDetail") == 1 and days and begin >= "2018-01-01":
        if all(d.get("readDate") and seconds(d.get("readTime")) for d in days):
            values = [d["readTime"] for d in days if begin <= local_day(d["readDate"]) <= end]
            if values:
                book["periodSeconds"] = sum(values)
    return book


def notes(api, key, counts, begin, end):
    raw = {}
    if counts.get("noteCount") != 0:
        raw = api("/book/bookmarklist", bookId=key)
        if counts.get("noteCount") and not raw.get("updated"):
            raise FetchError("笔记本显示有划线，但未收到划线内容，请检查接口权限。")
    reviews = pages(api, key) if counts.get("reviewCount") != 0 else ()
    page = dict(bookId=key, updated=raw.get("updated") or [],
                chapters=raw.get("chapters") or [], reviews=reviews)
    return [r for r in official_notes({"notes":[page]}) if begin <= r["date"][:10] <= end]


def collect(api, year, until, *, include_notes=True, progress=None, report=warn):
    begin, end = f"{year}-01-01", until.isoformat()
    summary = api("/readdata/detail", mode="annually",
                  baseTime=int(datetime(year, 1, 2, 12).timestamp()))
    if not {"baseTime", "shareInfo", "dailyReadTimes", "totalReadTime", "readDays"} & summary.keys():
        raise FetchError("未识别年度统计，无法确认数据范围。")
    daily, totals = calendar_data(api, summary, year, until)
    share = summary.get("shareInfo") or {}
    finished = {str(k) for k in share.get("finishReadingBookIds") or []}
    verify = set()
    if not finished and share.get("finishReadingCount") != 0:
        report("缺少年度读完列表，仅按可核实的单书完成日期统计，书架可能不全。")
        verify = {str(k) for k in share.get("hadReadingBookIds") or []}
    books, entries = [], []
    notebooks = {}
    for row in (pages(api) if include_notes else ()):
        # sort is the newest note timestamp. Older notebooks cannot have target-year notes.
        if row.get("sort") and stamp(row["sort"]) >= 10**9 and local_day(row["sort"]) < begin:
            continue
        if row.get("noteCount") != 0 or row.get("reviewCount") != 0:
            notebooks[str(row["bookId"])] = row
    keys = sorted(finished | verify | notebooks.keys())
    missing = 0
    for i, key in enumerate(keys, 1):
        if progress:
            progress(i, len(keys))
        elif i % 20 == 0:
            print(f"已处理 {i-1}/{len(keys)} 本候选书。", flush=True)
        row = notebooks.get(key)
        items = notes(api, key, row, begin, end) if row else []
        if key not in finished and key not in verify and not items:
            continue
        details = api("/book/readinfo", bookId=key)
        if str(details.get("bookId",key)) != key:
            raise FetchError("单书阅读明细与请求的书目不符。")
        if not items and key not in finished and not begin <= local_day(details.get("finishedDate")) <= end:
            continue
        info = (row or {}).get("book") or {}
        if not info.get("title") or not info.get("cover"):
            result = api("/book/info", bookId=key)
            info = {**info, **(result.get("book") or result)}
        if not info.get("title") or str(info.get("bookId", key)) != key:
            raise FetchError("未取得对应书目信息，已停止以避免错配。")
        book = book_record(key, info, details, begin, end)
        if key in finished and not book["finish"]:
            missing += 1
            book.pop("finished", None)
        if items or begin <= book["finish"] <= end:
            books.append(book)
            entries.extend(items)
    if missing:
        report(f"{missing} 本年度读完书缺少完成日期，未列入按日期排序的书架。")
    return dict(year=year, until=end, books=books, entries=entries, daily=daily, totals=totals)


def cover(folder, book):
    if not book["cover"] or not re.fullmatch(r"[\w-]+", book["id"]):
        return False
    try:
        url = urlsplit(book["cover"])
        if url.scheme not in ("https","http") or url.netloc not in COVER_HOSTS:
            return False
        # Only public cover images on known hosts, always HTTPS, never send API headers.
        path = url.path + ("?"+url.query if url.query else "")
        status, data = request(url.netloc, path, 5*1024**2)
    except (OSError, ValueError, http.client.HTTPException, FetchError):
        return False
    if status != 200:
        return False
    for magic, suffix in [(b"\xff\xd8\xff",".jpg"),(b"\x89PNG\r\n\x1a\n",".png"),(b"RIFF",".webp")]:
        if data.startswith(magic) and (suffix != ".webp" or data[8:12] == b"WEBP"):
            with (folder/(book["id"]+suffix)).open("xb") as f:
                f.write(data)
            return True
    return False


def fetch(api, args):
    today = date.today()
    until = min(args.until or today, today, date(args.year, 12, 31))
    if until.year != args.year:
        raise FetchError("指定年份或截止日不在可用范围内。")
    work = args.out
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise FetchError("请为本次取数指定新的空工作目录，以免混入其他账号或年份的数据。")
    raw = collect(api, args.year, until)
    if not raw["books"]:
        raise FetchError("没有找到可核实的读完日期、划线或划线评。")
    source = work/"input.json"
    save(source, raw)
    scan(argparse.Namespace(input=source, year=args.year, out=work, until=until))
    if not args.no_covers:
        folder = work/"covers"
        folder.mkdir()
        count = sum(cover(folder, book) for book in raw["books"])
        print(f"已保存 {count}/{len(raw['books'])} 张封面，缺图使用文字书脊。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="command")
    sub.add_parser("check", help="验证授权，不保存响应")
    run = sub.add_parser("fetch", help="读取本年度记录并创建选稿索引")
    run.add_argument("year", type=int)
    run.add_argument("out", type=Path)
    run.add_argument("--until", type=date.fromisoformat)
    run.add_argument("--no-covers", action="store_true")
    args = parser.parse_args()
    try:
        api = Gateway()
        if args.command == "check":
            page = api("/user/notebooks", count=1)
            if not {"books", "totalBookCount", "totalNoteCount"} & page.keys():
                raise FetchError("未确认笔记读取权限，请检查连接。")
            print("微信读书已连接，个人笔记接口可用。")
        else:
            fetch(api, args)
        if api.upgrade:
            warn("腾讯提示有新版接口说明，建议维护者检查兼容性。")
    except FetchError as e:
        parser.exit(1, f"{e}\n")
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        parser.exit(1, "记录字段或时间格式异常，未完成取数，请核对官方接口版本。\n")
    except OSError:
        parser.exit(1, "读取或保存失败，请检查工作目录和文件权限。\n")


if __name__ == "__main__":
    main()
