---
name: motion-template-factory
description: 从上传或指定抓取的对标视频提炼完整镜头动效组，重建可编辑库，验证换真人与新内容，并按有证据、可恢复的状态机封装 MotionGit .motion 模板。用于打造第三套及后续新风格、补齐提炼流程或跨 WorkBuddy/Codex 接续；使用已发布风格剪新一期时转该风格的剪辑入口。
---

# 对标视频 → Motion 模板工厂

交付目标是可独立复用的 MotionGit 作者 .motion、可编辑源工程、真实输入合同、示例与验证范围。只有视频没有源码时称“参考重建”，不称提取到了原作者源代码。本 Skill 负责制造模板；既有清朗、小Lin库保持独立。当前1.1.0以模型无关的Harness辅助执行，保护真实结果并保留创作空间。

## 先恢复，后执行

1. 用户给项目目录时先读其 SKILL.md、project.json、HANDOFF.md，运行 scripts/pipeline.py status --project 目录；以文件核验后的首个未通过节点继续。没有项目时 init 创建隔离项目，不重用旧片时间轴/通过标记。
2. 已有 .motion 用来剪新一期：读其实际包入口。清朗/小Lin优先读对应 current.json 与现有 qinglang-motion-edit / xiaolin-motion-edit Skill；不重跑新风格工厂。新对标要造新风格才走下列九节点。
3. 先读 [历史沉淀及风格边界](references/legacy-and-routing.md)。具体运行到哪个节点，再读 [节点操作](references/stage-playbook.md) 对应部分；报告/目录结构读 [证据合同](references/evidence-contract.md)。不要一次展开历史所有工程。
4. 用户需要商业IP动效共享、多套主/副字体独立搭配时，读 [共享动效与字体主题组合](references/business-ip-composition.md)。该模式默认由AI根据IP定位、本期内容、真实字体与当前渲染自主选配主题及文字角色，内部比较并验证，不等待用户挑字体或逐套批准；用户明确指定时优先遵从。分离机制、文字角色与主题；不自动改动已有风格的冻结基准，也不把设计合同冒充已经实现的主题运行时。

## 严格状态机

00-intake → 01-observe → 02-pilot → 03-library → 04-trial → 05-encoded → 06-package → 07-cleanroom → 08-release

- 固定节点、产物角色及检查方法在 workflow.json。脚本 next 生成待填报告；AI完成实际工作和内部返工后 accept。用户不填参数、不逐组审批；已有授权内自动继续。必要输入/实际能力缺失时 block 记录具体缺项，继续不受影响的工作，不能把等待当通过。
- 不编辑 state.json/receipts 来跳关，不删除必验项，不添加万能 skip/force。源码、输入、证据或适用规则变化后，status 自动使最早受影响节点及下游失效；reopen 记录主动返工原因。历史收据和文件保留。
- 每节点保留不可变快照。观察目录、pilot、完整库、试剪、封装源、独立实例分别放在 artifacts/对应节点；后续产物不覆写前节点文件。运行缓存/输出写实例，不写冻结模板核心。
- lessons.json 已按 workflow/style 范围沉淀两套经验；每次 next 给出本节点适用项。反馈先保存有来源的 JSON，再执行 feedback。项目内新反馈不自动升级成全局规则，先确认适用范围并修实际代码/合同和回归证据。
- 此脚本验证顺序、覆盖、时点范围、文件与摘要的对应，并要求真实观察声明；它不具备自动判断语义、看图、听音或审美认可的能力。AI必须实际观察，不能为了过门禁填写未做过的观看/试听。内部通过不等于用户认可。

## 制作必须保留的关系

按完整镜头配方记录：表达用途、台词关系、对象/载体、人物/素材/字的前后层次、背景、进入/推进/阅读/退出、声音与前后镜交接。相同皮肤可共组件，不同表达和编舞保留不同配方；变体与来源时间码不能丢。目录生成原片切片、关键过程帧与统一对照审核页，同时提供原片和片段内时间；不另维护易漂移的手写目录。

先做少数代表性高风险 pilot，验证完整动态和替换参数，再扩大到所选范围。全部组都可渲染不等于都适合本期使用。内容、事件、每画幅几何与受保护风格分开；查现有源码/材质函数，禁止用统一卡片/淡入消解不同组。容量、数量、字体缺字、时长、载体和前后衔接均为真实输入合同。

新口播先理解全文与真实素材，再按关系→对象→载体查库和选镜。人物/字幕/动作/媒体源区间共用本期真实语音时钟，强调和正文各有事件；不平均分字冒称词级、不让答案抢说、不沿用旧人物蒙版。横竖共用内容和时点，分别构图并保留动作机制。普通字幕不算独立强调。

背景音乐按本期内容自动选择，FX按实际可见动作和题材选择，独立人声/FX/BGM；指定歌曲、无配乐等遵从用户。曲数、FX数、统一响度阈值不作通用审美指标。真实编码逐版看过程与烧字幕，实际连续观看试听；只有抽帧/信号分析就按真实方法记录，不能假称已完整看听。

## Harness是脚手架，保留模型判断

先读 [Harness执行与自由度](references/harness-use.md)。新项目默认启用；旧项目用upgrade-harness显式升级并保留历史。doctor实际检测工具，不推断模型拥有看图/试听能力。next自动产出当前节点的TASK.md、work-order.json和可编辑plan.json；任务可按组/画幅聚焦，模型可拆、合、重排内部步骤，不以计划勾选数验收。

默认执行环：next/dispatch → 模型自主完成产物 → preflight → 必要时review-packet → 实际观察后record-review → accept。02/05/07必须另做一次面向真实结果的复核；它可以由同模型在后续动作完成，不强制另开代理或指定模型。复核不直接复制作者自评，必须引用本次参考/输出视频和过程帧，检查当前全部承诺画幅。源码、参数、报告或图帧变化后旧复核失效。

硬门禁只保护来源/语义真实、完整关键机制、时间与输入接口、声明画幅和检查证据。选组、留白、节奏、构图、工具路线、原生函数复用与同风格创新由模型决定；记录intentional_adaptations即可表达有理由的适配，仍按核心结果验收。审美改进意见写advisory，不设像素相似度、统一运动数、固定代表组数或任意总分阈值。连续同错三次只提示换诊断策略，不限制创作次数。没有新证据的关键不确定性不能靠“自由发挥”冒称通过。

## 命令由 AI 执行

~~~powershell
# 将 <skill-dir>、<project-dir> 和 <reference-video> 替换为实际路径。
python "<skill-dir>/scripts/pipeline.py" init --project "<project-dir>" --name "新风格" --style-id new-style --reference "<reference-video>"
python "<skill-dir>/scripts/pipeline.py" status --project "项目绝对路径"
python "<skill-dir>/scripts/pipeline.py" next --project "项目绝对路径"
python "<skill-dir>/scripts/pipeline.py" probe --project "项目绝对路径"
python "<skill-dir>/scripts/pipeline.py" accept --project "项目绝对路径" --report "reports/实际节点报告.json"
python "<skill-dir>/scripts/pipeline.py" reopen --project "项目绝对路径" --stage 04-trial --reason "本期真人或词级时钟发生变化"
python "<skill-dir>/scripts/pipeline.py" block --project "项目绝对路径" --reason "具体缺少的输入或执行能力"
python "<skill-dir>/scripts/pipeline.py" preflight --project "项目绝对路径" --report "reports/实际节点报告.json"
python "<skill-dir>/scripts/pipeline.py" review-packet --project "项目绝对路径" --report "reports/实际节点报告.json"
python "<skill-dir>/scripts/pipeline.py" record-review --project "项目绝对路径" --packet "实际packet.json" --assessment "实际assessment.json"
~~~

默认双画幅及真人验证，因为本项目的目标如此；用户只要一种画幅或纯图形模板时 init 显式设置 --layouts landscape 或 --no-presenter，并收窄交付声明。缺真人试剪素材不能默默把项目改成纯图形以通关；先做能做的库，保持04待验证。主动找对标时使用当前可用的搜索/下载能力并核对来源，不绕登录/权限限制或伪造抓取结果。付费生成、外部发消息、公开发布不由本 Skill 额外授权。

## 封装与跨软件交付

封装时先读取真实可信的 MotionGit 作者工具与当前规范，使用其 scan/pack/inspect；不要仅改后缀或自行编造兼容清单。当前本机已观察的工具线索见 legacy-and-routing.md；需要联网核实时使用官网/主要来源，不把历史版本号说成最新。

把方法和允许随包的运行资源放入作者包，原片、私人人物/旁白、原完整样片、历史工程和凭据留包外。仅给待发包与第二份独立输入在新目录从公开入口运行；不回读原工程。发生修正，回退受影响节点、重新封包并重做独立复用。

08结束时保存版本、SHA256、源码入口、实际支持的画幅/平台、真人/声音验证范围、认可原话与对象（只有确有用户原话时写 user-approved），及剩余限制。新风格的发布指针只指向该风格，保留旧版；不自动对外发布。

三个客户端通过同一个项目目录接续。其它客户端未自动发现此 Skill 时，直接让它读取项目 SKILL.md；本机工具路径在 toolchain.json，可随 Skill 文件夹迁移修正。每次仅一个客户端写工程，writer.lock 记录PID；中断后先确认原进程已停止再清该精确锁文件，不并发重跑。
