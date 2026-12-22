# What WeRead · 同人作者读书特刊

这一年，你在不同的书里反复划下了什么？哪些动作、对白和意象，让你想留着以后写进故事里？

What WeRead 用你的微信读书划线和批注制作一组 3:4 竖版海报。从年度书架、阅读轨迹翻到跨书母题和写作素材，最后一页是私人文学奖和新年许愿券。书中原句与对应批注逐字保留。

[下载完整 Skill](./what-weread.zip) · [查看 Skill 说明](./what-weread/SKILL.md)

## 在网页 AI 中使用

选择支持安装自定义 Skill、执行 Python、联网并能安全配置密钥的 AI。上传 `what-weread.zip` 后发送下面这句话。若平台有专用的 Skill 安装入口，先在那里导入 ZIP。

> 请安装并使用附件中的 what-weread，读取我的微信读书年度记录、个人划线和批注，生成今年的同人作者读书特刊。若尚未连接，只告诉我下一步怎么做。

首次使用时，在[微信读书官方页面](https://weread.qq.com/r/weread-skills)获取 API Key，通过平台的密钥设置提供给运行环境，变量名为 `WEREAD_API_KEY`。不要把密钥发到聊天里。Skill 内置取数脚本，无需再装其他 Skill。

## 在本地 CLI 或 Obsidian AI 中使用

将 ZIP 中的 `what-weread` 整个文件夹放进宿主的 Skill 目录。以支持项目级 Skill 的 CLI 为例，在存放 ZIP 的项目根目录按所用工具执行其中一条命令。

```sh
# Codex
python -m zipfile -e what-weread.zip .agents/skills

# Claude Code
python -m zipfile -e what-weread.zip .claude/skills
```

Obsidian 里的 AI 需要支持加载 Skill、读取已授权的笔记和执行脚本。按插件或其底层 CLI 的方式安装。在库中打开对话，或将库路径提供给 AI。

> 请用 what-weread 只读当前 Obsidian 库里的微信读书记录，沿用已有母题和素材分类，回查原始划线及批注，制作今年的读书特刊。

本地笔记无需 API Key，目录可自定义。没有预先分类也可以使用，AI 会根据个人记录临时归类。只有统计或书单时，无法还原个人划线和跨书母题。

## 输出与隐私

- Python 3.10+ 可完成取数、扫描和离线 HTML 排版。导出高清 PNG 需要可用的浏览器工具，或 Node.js、playwright-core 和兼容浏览器。详见[选稿与导出](./what-weread/references/editing.md)。
- 使用所选 AI 的模型额度。送交模型分析的文字可能包含私人批注。工作目录包含原始记录和索引，请单独保管，分享前检查海报内容。
- 取数方式和授权说明见[微信读书连接指南](./what-weread/references/official.md)。
