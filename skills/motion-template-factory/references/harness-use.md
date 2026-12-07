# Harness执行与自由度

1.1.0在九节点状态机上增加任务上下文、真实媒体核验、当前证据复核和结构化纠错。程序承担可确定的检查，把模型注意力留给观察、语义、剪辑与创新。它不绑定某家API、某个模型或某个客户端，不自动调用外部付费模型。

## 固定结果，开放方法

| 必须可靠的结果 | 模型自行判断的空间 |
| --- | --- |
| 源片和观察记录真实，参考重建不冒称原源码 | 如何拆完整镜头组、合并变体与选择代表组 |
| 关键表达、动作机制和声音/时钟对应成立 | 选组、素材、留白、章节连接、动静节奏 |
| 声明可替换的接口和画幅实际可运行 | 构图、路径、几何、技术实现和同风格扩展 |
| 当前输出有真实解码和观察证据 | 工具选择、任务拆分、合并、内部执行顺序 |
| 缺项和不确定性如实保留 | 有证据的适配、改进和更好的替代方案 |

不用“全都一模一样”的总分或像素差替代判断，也不要求按建议计划逐条照做。重建pilot要保住参考关键机制；换新内容/画幅时允许有理由地改变空间与路径。某次具体审美意见不会自动变成所有后续视频的硬限制。

## 当前客户端先测能力

doctor产生实际工具路径/版本报告，vision、continuous_playback_observation和listening默认not-tested。FFmpeg存在只证明可解码，不能代表模型能听。AI试用当前客户端真实的看图/播放/听音能力后补本项目观察记录；没有能力就明确留缺项，不能在弱模型侧凭空勾选。需要时可以请求更合适的观察手段，非关键独立工作继续完成。

## 给模型一个小而完整的任务

next自动生成：

- TASK.md：当前目标、完成条件、自由空间与下一步。
- work-order.json：只含当前节点的操作说明、相关教训、已通过产物路径与项目范围。
- plan.json：可编辑的初步工作提案；可拆、可合、可重排，不是额外门禁。

已有全库目录时可用dispatch --focus G01/portrait聚焦一组，自动给出该组的局部上下文。也可用自然语言焦点，例如“先检验人物后置字的蒙版”。这只是帮助分配注意力，不允许少做项目原先承诺的覆盖范围。

~~~powershell
# 将 <skill-dir> 替换为已安装的 Motion 工厂目录。
python "<skill-dir>/scripts/pipeline.py" doctor --project "工程路径"
python "<skill-dir>/scripts/pipeline.py" next --project "工程路径"
python "<skill-dir>/scripts/pipeline.py" dispatch --project "工程路径" --focus "G01/portrait"
~~~

## 程序先查它能确实检查的事

preflight先运行原有节点合同，再实际调用ffprobe和FFmpeg完整解码视频/音轨。长文件分成相邻片段覆盖，不因一次工具调用拖很久而遗漏后半片；同内容摘要的证据可在项目内缓存。实际横竖尺寸须符合所声明画幅，矩阵中的当前编码必须真实列为成片。

这些检查能拦截把文字文件改成mp4、损坏编码、空缺音视频流、错画幅、旧摘要、错输入/旧包、缺字段/未完成检查。它们不能判定“动效像不像”“讲得对不对”“音乐好不好听”。技术结果只写技术结论。

出错时产生diagnostics JSON，包含当前问题、具体修正提示和同错重复次数。三次同错只建议重新诊断/换方法，既不自动降标准，也不强制停止创作。preflight不自动执行报告里编写的shell命令，不靠重试撞成功。

## 关键节点从结果出发复核

02代表组复刻、05当前成片、07独立复用要求结果复核。其它节点沿用已有检查，避免给所有小动作增加审批层。先把作者报告写成真实待验结果，preflight通过后生成review-packet：

- packet.json绑定本次报告、源码、参数、素材、编码及技术证据摘要。
- 自动解码生成当前视频的过程帧，记录请求位置和实际decoded_pts，两者分开；默认采样仅帮助定位。
- comparison.html汇集实际参考与输出视频、图帧，供连续播放与检查。
- assessment.json初始为unreviewed，要求逐项观察与当前证据ID。

02报告增加comparisons数组：

~~~json
{"comparisons":[{
  "target":"G01",
  "reference":"artifacts/01-observe/G01.mp4",
  "output":"artifacts/02-pilot/G01-rebuild.mp4",
  "preserved_mechanisms":["人物让位后载体进入，逐项推进，再回人物"],
  "intentional_adaptations":["竖屏调整两纸面上下错位，保留透视与焦点交接"]
}]}
~~~

reference必须来自已观察目录，output须是本节点当前产物；不能拿旧片或任意另一素材当对照。05/07可增加重要组对照，且须覆盖全部承诺画幅的当前编码。

默认每视频约10%/50%/85%取样，不能据此声称每个阶段均已看全；模型可在报告的相应视频artifact增加review_points=[{time,purpose},…]，例如重点前/可读/收定、接缝、特定动作中段。采样数量没有固定审美门槛，复杂动作按需要加密并实际连续观察。原片绝对时码须再根据01真实切片映射，decoded_pts不是原片时码的替代。

逐项复核的decision为pass/revise/uncertain；引用当前V视频/F帧ID，记录真实observed和issues。listening/encoded-playback必须引用视频，不能只引用静帧。原片对照必须实际覆盖参考和当前输出，所有声明成片均须观察。可用intentional_adaptations解释为何修改，以及核心机制和可读性如何保留。issues区分critical/advisory；advisory与有理由的适配不会挡住合格结果，未解决critical或关键uncertain则返工。

复核是一项单独的结果观察动作，可以由同模型完成；没有实际使用独立模型就不声称独立模型审查。另开代理、指定强模型、逐镜用户审批都不是本Harness的默认要求。

record-review只接受当前packet的观察记录，保存独立收据，再accept推进节点。修改源码、参数、报告、音轨、输出、帧图后，旧review不可复用。不要编辑packet或收据来改完成条件，改实际产物并重生成证据。

~~~powershell
python "<skill-dir>/scripts/pipeline.py" preflight --project "工程路径" --report "报告路径"
python "<skill-dir>/scripts/pipeline.py" review-packet --project "工程路径" --report "报告路径"
# AI真实观察后填写返回的assessment.json
python "<skill-dir>/scripts/pipeline.py" record-review --project "工程路径" --packet "packet路径" --assessment "assessment路径"
python "<skill-dir>/scripts/pipeline.py" accept --project "工程路径" --report "报告路径"
~~~

## 迁移与可验证边界

新init默认复制harness-policy到项目.pipeline/harness.json。旧项目upgrade-harness保留已有文件和历史收据；若已有节点通过，会从00重新核验已完成产物，避免旧passed假装满足新门禁，并不要求把已有动画从头重做。修改保护条件会使对应旧验收失效；修改自由的plan.json不会。

目前验证的是控制流程、真实媒体工具和证据追溯；不同客户端/模型的输出质量须使用同一输入与验收标准实际比较，不能从脚本测试推导弱模型获得相同审美。Harness能降低遗漏、减轻上下文负担、暴露和回流错误，不能补造模型未能观察或理解的信息。跨客户端共享同一项目文件，每次只一个写入者。
