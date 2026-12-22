# What WeRead · 同人作者读书特刊

## 方式一｜网页版 AI

如果你的 AI 支持从 GitHub 安装 Skill、执行 Python、联网和安全配置密钥，直接复制这段话到对话框。

```text
请帮我从以下 GitHub 仓库安装 What WeRead Skill。

https://github.com/XueweiW-21/what_weread

安装完成后，引导我连接微信读书账号，并使用这个 Skill 生成今年的年度阅读特刊。
```

## 方式二｜本地 CLI 或 Obsidian AI

在 Claude Code、Codex 或支持安装 Skill、读取本地笔记和执行脚本的 Obsidian AI 中，复制这段话到对话框。

```text
请帮我安装以下 GitHub 仓库中的 what-weread Skill。

https://github.com/XueweiW-21/what_weread

优先读取我已授权的本地微信读书笔记、Obsidian 原子笔记和素材集，自动识别目录及已有分类。
如果没有本地阅读记录，再引导我连接微信读书 API。

安装完成后，生成今年的年度阅读特刊。
```

安装后再次使用，只需说「用 What WeRead 帮我生成今年的年度阅读特刊」。

## 关于 What WeRead

这一年，你在不同的书里反复划下了什么？哪些动作、对白和意象，让你想留着以后写进故事里？

What WeRead 用你的微信读书划线和批注制作一组 3:4 竖版海报。从年度书架、阅读轨迹翻到跨书母题和写作素材，最后一页是私人文学奖和新年许愿券。书中原句与对应批注逐字保留。

[下载完整 Skill](./what-weread.zip) · [查看 Skill 说明](./what-weread/SKILL.md)

## 连接阅读记录

使用本地笔记无需 API Key。在 Obsidian 库中打开对话，或将库路径提供给 AI。目录可自定义，没有预先分类也可以使用，AI 会根据个人记录临时归类。只有统计或书单时，无法还原个人划线和跨书母题。

首次连接微信读书时，在[微信读书官方页面](https://weread.qq.com/r/weread-skills)获取 API Key，通过平台的密钥设置提供给运行环境，变量名为 `WEREAD_API_KEY`。不要把密钥发到聊天里。Skill 内置取数脚本，无需再装其他 Skill。

## 手动安装 ZIP

如果平台只支持从文件安装 Skill，请在安装入口导入 [what-weread.zip](./what-weread.zip)。

将 ZIP 中的 `what-weread` 整个文件夹放进宿主的 Skill 目录。以支持项目级 Skill 的 CLI 为例，在存放 ZIP 的项目根目录按所用工具执行其中一条命令。

```sh
# Codex
python -m zipfile -e what-weread.zip .agents/skills

# Claude Code
python -m zipfile -e what-weread.zip .claude/skills
```

## 输出与隐私

- Python 3.10+ 可完成取数、扫描和离线 HTML 排版。导出高清 PNG 需要可用的浏览器工具，或 Node.js、playwright-core 和兼容浏览器。详见[选稿与导出](./what-weread/references/editing.md)。
- 使用所选 AI 的模型额度。送交模型分析的文字可能包含私人批注。工作目录包含原始记录和索引，请单独保管，分享前检查海报内容。
- 取数方式和授权说明见[微信读书连接指南](./what-weread/references/official.md)。
