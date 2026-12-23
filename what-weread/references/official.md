# 连接微信读书或使用个人导出

## 首次使用

What WeRead 包含 Python 3.10+ 标准库脚本，可直接访问腾讯官方接口。无需安装其他 Skill。用户提供笔记或导出时优先使用已有数据，无需联网验证。只在用户授权的环境中读取。

1. 先运行 `python -X utf8 scripts/weread.py check`。只请求一项笔记本概览来验证连接，不展示书名、密钥或响应内容，不保存数据。
2. 如果提示缺少授权，告知用户「请到[微信读书官方页面](https://weread.qq.com/r/weread-skills)获取 API Key，在运行环境中配置 `WEREAD_API_KEY`。完成后回复『已连接』。」
3. 用户可用宿主的密钥管理功能配置同名环境变量并重新启动 AI 工具。也可以由用户亲自在本地终端执行下面的隐藏输入命令，再从该终端启动 AI 工具。这种方式仅对当前终端及其后续子进程生效。若授权失败，检查密钥配置或改用个人导出。

Windows PowerShell

```powershell
$secret = Read-Host '微信读书 API Key' -AsSecureString
$env:WEREAD_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
```

macOS 或 Linux 的 Bash 和 Zsh

```sh
export WEREAD_API_KEY="$(python3 -c 'import getpass; print(getpass.getpass("WeRead API Key: "))')"
```

## 同步和选稿

```sh
python -X utf8 scripts/weread.py fetch 2026 "WORK" --until 2026-12-31
```

- 换成实际年份和新的空工作目录，默认截止今天或目标年末。按本机时区处理单书与笔记时间。统计日历按服务器周期内的日期展示。总时长采用官方统计口径，可含听书。书架不混入有声专辑。未返回的时长留缺，不用阅读进度猜完成日。单书仅在官方允许展示明细时累计报告期内秒数。
- 按年度读完书单及笔记本概览逐书读取。接口可能返回其他年份的记录，脚本只保存本期有据的书目、个人划线与有对应原句的批注。个人书评、书签和热门划线不作划线评。年度书架依赖可核实的完成日期，留意缺失提示。响应异常或分页停滞时停止，说明失败原因，不以部分结果冒充完整年度。
- 默认从已知腾讯图片域名通过独立的无凭证请求保存书封到 WORK/covers。可加 `--no-covers`。失败时使用文字书脊。工作目录含私人数据，请放在分享目录外。不要将整个工作目录发给模型或用户，分批处理所需记录。所用 AI 服务仍会接收送入模型分析的文字。
- 成功后已有 WORK/input.json 和选稿索引，无需再扫描。按[选稿指南](editing.md)分别整理母题与写作素材并运行 rank。不能因为首次扫描没有原子卡就跳过归类。不要把私人索引、日志、密钥或未选笔记放进海报包。
- 接口依据腾讯 [网关说明](https://github.com/Tencent/WeChatReading/blob/main/skills/SKILL.md)、[年度统计](https://github.com/Tencent/WeChatReading/blob/main/skills/readdata.md)、[单书明细](https://github.com/Tencent/WeChatReading/blob/main/skills/book.md)和[个人笔记](https://github.com/Tencent/WeChatReading/blob/main/skills/notes.md)。脚本适配版本 1.0.7。出现升级提示时先完成本次任务，维护者核对字段后再更新。

## 生成后重置 Key

如果只为本次特刊授权，建议交付后及时重置。微信读书 App 入口为「设置 → 微信读书 Skill → 重置 Key」，网页版入口为「头像 → 微信读书 Skill → 重置 Key」。旧 Key 随即失效，之后需要联网取数的工具要重新配置。重置不会删除已导出的文件。详见[微信读书 API 使用许可及服务协议第 3.3 条](https://weread.qq.com/policy?type=api_agreement)。

## 使用已有导出

在工作目录编制 input.json。以下完全虚构，只展示结构。bookId 统一用字符串。日期按读者时区归年，daily 键为公历日期，值为秒。有可靠的未读完状态时在书目写 `"finished":false`，也可提供 `"progress":"48%"`。只缺读完日期且状态不明时不要推断。缺记录则省略该键，有依据的未读日填 0。totals 只用于与 year 和 until 完全对应的区间。没有可靠统计可以删除 daily 或 totals。

```json
{
  "year": 2026, "until": "2026-12-21",
  "utcOffsetMinutes": 480,
  "books": [
    {"id":"a","name":"桥边","author":"示例甲","start":"2026-01-01","finish":"2026-01-03"},
    {"id":"b","name":"回声","author":"示例乙"}
  ],
  "daily": {"2026-01-01":1820,"2026-01-02":0},
  "notes": [
    {"bookId":"a","updated":[{"type":1,"markText":"他放下了伞。","createTime":"2026-01-02T15:01:00"}]},
    {"bookId":"b","reviews":[{"review":{"abstract":"门没有关。","content":"她还在等。","createTime":"2026-01-05T12:00:00"}}]}
  ]
}
```

notes 每项是一书一页，取官方响应中已解包的 updated、chapters 或 reviews 数组并加 bookId。createTime 支持 Unix 秒、毫秒或当地 ISO 时间。utcOffsetMinutes 只用于数值时间戳，未填则采用系统本地时区。涉及夏令时请先换算为当地 ISO 时间。可使用 `"totals":{"seconds":4200,"days":3}` 提供区间汇总。

若已有导出，直接使用以下 entries 数组代替 notes。原文 quote 必须有据，单纯划线省略 words。source 留本地核对，不会写入分享页。同一批数据只用一种导入方式。

```json
{"entries":[{"book":"a","date":"2026-01-03","ch":"桥头","quote":"他放下了伞。","words":"留给谁呢？","source":"原文件第 12 行"}]}
```

封面可将用户已提供或官方书目中公开的封面另存为 COVERS/书籍ID.jpg，也支持 png、webp。先确认是预期的封面来源，不能自动访问笔记正文中的任意链接。没有书封就使用文字书脊。如果只有年度截图和书单，可以生成有证据的书架与统计，不能推断读者划了哪句话。
