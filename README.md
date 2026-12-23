# What WeRead · 同人作者读书特刊

What WeRead 是一个为同人作者和喜欢攒写作素材的读者做的 Skill。它从你的微信读书划线和批注里，找出你在不同书中反复留意的母题，把当时划下的原文和写下的想法一起收进一组 3:4 年度海报。


特刊从年度书架和阅读轨迹开始，接着是跨书母题关系图、最多三张母题特写和两张写作素材页。翻到最后，还有年度私人文学奖和一张留给明年的许愿券。

## 年度母题与摘录 · 凝视

<p align="center">
  <img src="./docs/annual-motif.png" width="540" alt="年度母题「凝视」海报。三段摘录分别写毕业照里的目光、母亲认出的毛衣和演员谢幕时望向的座位，每段下方保留对应批注。">
</p>

这张样稿由 What WeRead 用测试数据生成。三本书的书名、作者、摘录和批注均为虚构。页首题词译自约翰·伯格的 [《观看之道》](https://www.penguin.co.uk/books/56465/ways-of-seeing-by-berger-john/9780141035796)。

## 如何安装

两种方式使用同一个 Skill。选适合你的对话框，复制对应的提示词即可。

### 方式一｜网页版 AI

适用于能从 GitHub 安装自定义 Skill、运行 Python、联网并安全配置密钥的平台。

```text
请从以下 GitHub 仓库安装 what-weread Skill。

https://github.com/XueweiW-21/what_weread

安装后，引导我连接微信读书，读取今年的阅读记录、个人划线和对应批注，生成同人作者读书特刊。
如果尚未授权，先只告诉我下一步怎么做。
```

首次连接时，从[微信读书官方页面](https://weread.qq.com/r/weread-skills)获取 API Key，在平台的密钥设置中配置 `WEREAD_API_KEY`。What WeRead 已内置取数脚本，无需另装微信读书官方 Skill。

### 方式二｜本地 CLI 或 Obsidian AI

适用于 Claude Code、Codex 和支持加载 Skill、读取本地文件并运行脚本的 Obsidian AI。可以在笔记库里打开对话，或告诉 AI 允许读取的目录。

```text
请从以下 GitHub 仓库安装 what-weread Skill。

https://github.com/XueweiW-21/what_weread

请只读我授权的本地微信读书笔记和 Obsidian 库，自动识别目录，沿用已有的母题和素材分类。
回到原始记录核对划线和批注，生成今年的同人作者读书特刊。
如果找不到本地阅读记录，再引导我连接微信读书 API。
```

使用本地笔记无需 API Key，也不用改文件夹名。没有原子笔记时，AI 会根据原始划线和批注临时归类，不写回笔记库。

<details>
<summary>无法从 GitHub 直接安装？手动导入 ZIP</summary>

下载 [what-weread.zip](./what-weread.zip)，在平台的 Skill 安装入口导入。也可以将 ZIP 中的 `what-weread` 文件夹解压到本地工具的 Skill 目录。在存放 ZIP 的项目根目录，按工具选择一条命令。

```sh
# Codex
python -m zipfile -e what-weread.zip .agents/skills

# Claude Code
python -m zipfile -e what-weread.zip .claude/skills
```

</details>

安装后再次使用，只需说「用 What WeRead 帮我生成今年的年度阅读特刊」。

## 运行要求与输出

- 取数、整理记录和生成离线 HTML 需要 Python 3.10 或更高版本，仅用标准库。
- 导出高清 PNG 需要可用的浏览器工具，或 Node.js、`playwright-core` 和兼容的浏览器。具体步骤见[选稿与导出](./what-weread/references/editing.md)。
- 微信读书 API Key 用于授权读取个人记录。母题分析和素材归类使用你所选 AI 的模型额度。只有书单和时长、没有个人划线时，无法生成有原文依据的母题和素材页。

## 安全与隐私

- **用完后重置 Key**　如果只为这次特刊授权，建议生成后及时重置。打开微信读书 App「设置 → 微信读书 Skill → 重置 Key」，或在微信读书网页版点击「头像 → 微信读书 Skill → 重置 Key」。重置后旧 Key 失效，其他使用同一 Key 的工具也需要更新。[查看官方授权说明](https://weread.qq.com/policy?type=api_agreement)
- **笔记权限**　只授权需要分析的目录。即使笔记存在本地，交给云端模型分析的片段也可能包含私人批注。使用前请确认所选 AI 的数据处理方式。
- **分享范围**　工作目录包含原始记录和选稿索引，请单独保管。分享前逐页检查选中的原文和批注，尤其是姓名、私人经历及未公开的创作内容。

## 免责声明

What WeRead 是独立项目，与腾讯及微信读书无官方隶属关系。接口可用性、数据完整度和导出效果受微信读书及所用 AI 平台影响。AI 归纳的母题和写作分类带有主观性，引用、题词出处和统计结果请对照原始记录核实。

请仅处理你有权使用的记录。公开分享含书封、原文摘录或他人内容的海报前，请确认相应使用权限，并遵守[微信读书用户协议](https://cdn.weread.qq.com/app/weread_user_agreement_ios.html)及发布平台的规则。
