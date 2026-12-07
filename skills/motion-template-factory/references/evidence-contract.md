# 文件与证据合同

1.1.0额外使用 [Harness执行与自由度](harness-use.md) 中的真实媒体preflight、comparisons和02/05/07结果复核；下文是基础数据合同，不能只填作者自评就越过新的关键节点检查。任务计划是建议，完成条件保护真实结果和关键机制，不规定唯一创作方案。

## 工程文件

~~~text
项目/
  SKILL.md                 跨客户端入口
  project.json             名称、style_id、源路径、scope与layouts
  toolchain.json           主Skill路径与初始化时工具版本
  lessons.json             初始化时的规则快照及项目新反馈
  HANDOFF.md               脚本生成的当前节点与唯一下一步
  .pipeline/
    workflow.json          固定本项目使用的节点合同
    state.json             仅脚本修改
    receipts/              历史验收收据与文件/目录摘要
    writer.lock            操作期间互斥；结束自动移除
  artifacts/00-intake/…     每节点不可变产物
  reports/…                每次next产生新草稿，不覆写历史
  feedback/…               带来源的原始反馈
  .harness/                当前任务包、可编辑计划、技术缓存、诊断和结果复核
~~~

只有00的source-video可指包外实际源；其它产物/隐式引用均须在项目内。输入可复制到实例并记录原来源，便于交接。包内引用继续使用相对POSIX路径；项目索引允许本机绝对路径。不要把项目根或.pipeline目录当产物。

单文件按完整SHA256，目录按相对路径/字节摘要列表形成摘要；排除.git/node_modules/__pycache__/.venv，仅用于依赖与缓存，不允许把业务入口藏在这些排除项。目录中的符号链接/junction拒绝作为冻结证据。源代码目录被跟踪后，后续渲染输出须放在目录外，避免自改证据。

source-probe由probe命令实际调用ffprobe生成。它保留音视频流、duration、start_time、fps等原始字段和源SHA。probe不会执行转写、观看、下载或剪辑。

## 验收报告

next返回节点定义、允许的观察方法、必需产物角色和适用规则，并生成passed=false的草稿。AI执行实际工作后填下列结构，accept只接受当前节点：

~~~json
{
  "stage": "02-pilot",
  "unresolved": [],
  "artifacts": [
    {"role": "style-contract", "path": "artifacts/02-pilot/style.json"},
    {"role": "pilot-contract", "path": "artifacts/02-pilot/group.json"},
    {"role": "editable-source", "path": "artifacts/02-pilot/src"},
    {"role": "comparison-video", "path": "artifacts/02-pilot/comparison.mp4"},
    {"role": "pilot-review", "path": "artifacts/02-pilot/review.json"}
  ],
  "checks": [
    {"id": "full-motion", "passed": true, "method": "sequence-review",
     "finding": "这里写真实观察到的运动过程、差距、已修正结果和检查范围。",
     "evidence": ["artifacts/02-pilot/comparison.mp4", "artifacts/02-pilot/review.json"]}
  ],
  "applied_lessons": ["L01"],
  "notes": "其余本节点必需checks和适用lessons由next列出，必须全部填写。"
}
~~~

上例仅解释结构，并不是可通过的完整报告。每个必验check都需passed=true、允许的方法、具体观察和声明过的产物路径；任何额外失败check也会拒绝。未解决项不能清空来掩盖问题，先实际修复。没有user-approved字段，不让AI自封用户认可。

收据绑定报告本身、所有产物、catalog内实际引用的代码/媒体/审查、project合同、适用规则和workflow摘要。status逐节点重算，遇变化回退该节点及下游。只读status也会更新审计后的state和HANDOFF，因而使用writer.lock。主Skill源码升级不会静默改项目workflow；升级项目合同须重验。

门禁能检查可追溯性、覆盖和声明一致性，不能鉴别故意撒谎的“我听过了”或被人为篡改的整个本地状态系统；它是执行约束，不是防恶意签名系统。实际语义、画面和听感仍由执行者负责。

## 01：完整观察目录

group-catalog根为groups数组，每组至少包含下列字段；不确定事项另放uncertain，参数建议放suggested_parameters：

~~~json
{
  "groups": [{
    "id": "G01", "family": "comparison", "purpose": "比较优化前后",
    "relation": "对比", "carrier": "双纸面与人物", "context_before": "人物提出两个版本",
    "context_after": "返回人物解释结论", "sound": "实际听到的声音或明确未核实",
    "sources": [{"video": "input/reference.mp4", "start": 10.0, "end": 15.0,
      "clip": "artifacts/01-observe/G01.mp4",
      "frames": [{"time": 10.2,"path":"artifacts/01-observe/G01-enter.png"},
                 {"time": 12.0,"path":"artifacts/01-observe/G01-process.png"},
                 {"time": 14.8,"path":"artifacts/01-observe/G01-exit.png"}]}],
    "action_phases": [{"phase":"enter","observed":"实际入场"},
      {"phase":"progress","observed":"实际推进"}, {"phase":"hold","observed":"阅读阶段"},
      {"phase":"exit","observed":"载体退出/切镜及去向"}],
    "replaceable_inputs": ["前后两份文档与标签"], "uncertain": []
  }]
}
~~~

frames.time是原片秒数，必须在同source.start/end区间内；片段播放器按实际截取起点换算，不能只相信ffmpeg请求的近似seek点。各变体分别保存sources并观察完整动作。source-map还应说明已覆盖的原片区间、普通口播和剪辑节奏；代码不自动判断其中语义是否正确。

## 03：完整库

library-catalog同样以groups为根。观察到的ID必须保留/可映射，排除仅允许project.scope.excluded_groups明确列出的范围；不能用archive状态顶替可运行完成。

~~~json
{"groups":[{"id":"G01","status":"parameterized","contract":"artifacts/03-library/src/G01/contract.json",
  "tests":[{"layout":"landscape","kind":"replay","video":"artifacts/03-library/qa/G01/replay-l.mp4","review":"artifacts/03-library/qa/G01/replay-l.json"},
           {"layout":"landscape","kind":"changed-content","video":"artifacts/03-library/qa/G01/change-l.mp4","review":"artifacts/03-library/qa/G01/change-l.json"}]}]}
~~~

每个请求画幅均需replay与changed-content；示例只列横屏的两个条目。review需passed=true、具体findings及对应video_sha256。contract需真实inputs、invariants、action_phases、layouts及entry；entry相对contract目录，必须位于runtime-source内并实际存在。组合同还应记录语义/容量/风格/素材/声音/时间接口和原生绘图函数，而不是只满足字段存在。

## 04：新输入、词证据与分镜

trial-input：voice（本期采用音轨/有声视频路径）、voice_sha256；需要真人时还需presenter_video、presenter_kind="real-input"。真实输入不能等于对标原片摘要。采用选段先生成正确裁切的本期音轨，保留源到选段映射和完整原声边界。

word-evidence：voice_sha256、method（asr-corrected / forced-alignment-reviewed / local-listening-reviewed）、clock="voice-file-seconds"、words=[{text,start,end},…]。这是门禁检查的最小字段，还必须保存原始ASR/对齐结果、工具与版本、修订、裁切映射、实际核听范围和词索引。时点单调且在音轨时长内；正好落在范围内不代表识别或含义正确。

editorial-plan逐镜绑定：原句/词索引→关系/目的→候选与排除→选中组→实际素材区间→人物/图形/媒体角色→卡片/正文/标签/强调事件→声音→进入/退出与前后衔接→各画幅几何。

## 05与07：当前编码矩阵

layout-matrix：layouts=[{layout,video,sha256,review},…]，须恰好覆盖project.layouts。每个review需video_sha256、continuous_viewing=true、listening=true、具体findings；另存实际播放环境、观察范围和时间。字段必须如实填写，无能力时留下未完成状态。

final-video / cleanroom-video角色可有多个产物；编码重点帧、音轨、接缝、完整解码报告作为补充evidence角色加入并绑定检查。声音仅技术分析不能填写listening=true。

## 06：作者包

packaging-report需package_sha256及scan/pack/inspect三个对象，各有实际command、exit_code=0、tool_sha256、log（项目内真实不含秘密的日志）。门禁另外检查ZIP条目安全、根motion.json身份与运行/参数/素材/AI/许可/完整性引用实际存在；不要求特定文件名替代manifest声明。

ZIP检查没有实现完整MotionGit规范验证，也不核准字体/音乐授权；仍须真实官方工具检查和asset-license-index实际核对。作者ZIP不是个人下载包，不含personal目录、凭据、宿主AGENTS/CLAUDE配置、node_modules等。

portable-source必须是与包内每个文件逐字节一致的作者源目录；库中每组实际运行入口的代码摘要必须出现在包内，避免只封了一个demo。若封装前需要重写运行代码，应先回03验证，再封装；不能悄悄换成另一套渲染器。复制源码保留原始字节，Windows换行转换也会改变摘要。

## 07：独立复用

cleanroom-input使用第二份实际voice与摘要；真人scope还需第二份真实人物录制和presenter_kind。它必须不同于04输入和原对标。cleanroom-review包含package_sha256、only_package_entry=true、hidden_author_dependencies=[]、tested_cases（至少defaults、changed-content、long-text、item-count、relocated-path），以及实际命令、环境与发现。layout-matrix同05。

只有目录隔离不证明已经在其它客户端实际运行，未测试的客户端/操作系统如实标未验证。

cleanroom-source必须是与06包内所有文件字节一致的解包目录；脚本逐文件核对。新的内容、参数、缓存与输出写在独立实例，不能修改这份冻结源来掩盖公开入口缺陷。

## 08：封版

release-receipt包含template_id、version、package_sha256、layouts（顺序同project）、presenter_verified（与项目scope一致）、verification_scope和limitations（即使无已知问题也用空数组明确表示）。release-package必须与06同摘要，才能证明就是07试用的包。内部认可与用户认可由具体声明及来源区分；不从当前节点passed推导任意未来输入自动达标。

发布时的current.json可在该模板库原子更新，但把其内容副本留在不可变release-receipt；本地模板更新不包括对外发布。

## 新反馈

将带来源的反馈写到feedback/具体ID.json：

~~~json
{"id":"P001","scope":"group","target":"G01","stages":["03-library","05-encoded"],
 "symptom":"实际发现的问题","rule":"本组必须保持的已验证关系","source":"用户原话、时间与具体文件/编码时点"}
~~~

feedback --file 文件追加项目lessons并从最早适用节点重新验收；其作用是让修代码、改合同和回归成为当前任务。style仅匹配项目style_id；group保留target，执行者仅对该组应用；episode不升级为模板门禁，留在单期。通用规则只有经范围判断后才维护到母Skill的lessons，不能把所有反馈复制成全局禁令。
