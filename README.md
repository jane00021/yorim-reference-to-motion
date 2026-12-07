# 从对标拆解到 Motion 模板

## 一键安装

在要使用这两个 Skill 的项目目录运行。需要 Node.js 22.20 或更高版本。

```bash
npx --yes skills add jane00021/yorim-reference-to-motion --skill reference-style-workbench motion-template-factory --yes
```

只装其中一个也可以。

```bash
npx --yes skills add jane00021/yorim-reference-to-motion --skill reference-style-workbench --yes
npx --yes skills add jane00021/yorim-reference-to-motion --skill motion-template-factory --yes
```

也可以把这句直接发给支持 GitHub Skill 安装的 Agent。

> 请从 GitHub 仓库 jane00021/yorim-reference-to-motion 安装 skills/reference-style-workbench 和 skills/motion-template-factory，安装后确认两个 SKILL.md 都能被发现。

Codex 可以用自带的 `$skill-installer` 按上述两个目录安装。使用 [Skills CLI](https://github.com/vercel-labs/skills) 时，可加 `--agent codex`、`--agent claude-code` 或 `--agent cursor` 指定客户端，加 `--global` 安装到用户目录。

## 可复制提示词

1. [拆解对标并生成风格面板](prompts/01_拆解对标并生成风格面板.txt) · 根据 Yorim 实战、旧风格提取规则和新工作台的面板合同整理。
2. [把实战流程沉淀成 Skill](prompts/02_把实战流程沉淀成Skill.txt) · 根据本次 Skill 制作请求、初始化过程和审核交接逻辑整理。

## 两个 Skill

- [reference-style-workbench](skills/reference-style-workbench/SKILL.md) · 上传对标，生成可审的风格 HTML 和封面工作台。确认后用真实口播试剪约 30 秒，再输出交接。源码与本次最终安装版一致。
- [motion-template-factory 1.1.0](skills/motion-template-factory/SKILL.md) · 读取经确认的风格证据和工程，由独立流程重建、验证并封装 MotionGit 模板。

拆解工作台运行时需要 Python 3.10+、FFmpeg 和 ffprobe。Motion 工厂的脚本需要 Python；媒体核验使用 FFmpeg 和 ffprobe，实际封装及换料验证需要可用的 MotionGit 作者工具和项目素材。

先用工作台完成面板审核和试剪确认，再由 Agent 把交接包交给 Motion 工厂。目前这一步由 Agent 接手，两个 Skill 尚无自动导入的实测流程。
