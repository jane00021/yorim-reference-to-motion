# Motion 模板项目执行入口

本项目使用 motion-template-factory。先读同目录的 toolchain.json，取得 skill_directory；读取该目录 SKILL.md。不要从旧聊天摘要或历史版本号猜当前进度。

然后运行：python "<skill_directory>/scripts/pipeline.py" status --project "本项目绝对路径"，读取 HANDOFF.md、project.json 和当前节点适用的 lessons.json 项。只有首个未通过节点可被接受。代码、参数、素材或成片变更会自动使相关验收失效。AI执行参数填写、实际观察、内部返工和节点验收，不让用户填JSON或逐镜确认。

1.1.0 Harness下，next会提供当前TASK.md、work-order.json和可编辑plan.json；模型可自主调整内部方法和任务拆分。先preflight做客观核验，02/05/07再review-packet实际观察后record-review，最后accept。审美建议和有理由的构图/路径适配不是额外硬限制。工具存在不代表模型拥有看听能力。旧项目先upgrade-harness，不倒填新门禁通过。

如果尚未有对标，保持00待输入；收到视频就 add-reference，再 probe/next。无真实素材、无法看动态或实际试听时如实记录缺口，不能填写未做过的观看或试听。已有两套模板不因项目初始化而被改动。

跨 WorkBuddy 国际版、国内版、Codex 时，交接整个工程目录与主 Skill 文件夹（或保持它们处于共同磁盘），每次只由一个客户端写。路径迁移后先修 toolchain.json 的 skill_directory；输入绝对路径变化时更新 project.json 并重新核验受影响节点，包内路径保持相对路径。
