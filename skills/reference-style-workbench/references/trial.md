# 试剪与后续交接

只用当前批准的面板和用户有权使用的新素材。选约 30 秒能讲完一个意思的段，优先覆盖必需的人物、字幕、证据切换和风格代表组；没有出现在本段的能力标记未验证。口播以实录为准，记录词点、保留素材读稳时间。画面按本期语义选对模块，声音随词意、界面动作和留白安排。采用已有且合适的原生编辑器或 Motion/Remotion 工程；缺组件可重新实现，留下可执行和可改的工程入口以及实际差异。原片的画面、话术和音轨留在对标区。

导出实际 H.264/AAC MP4；依次看开始、词点、动态入/稳/退、字幕遮挡、证据读区和结尾，试听人声、音乐和主要动作，核最终编码全片解码。把真试剪和适用的对照写进 `sections.pilots`。技术通过、观看感受和用户认可分别记录。只补试剪与反馈不会改变批准的风格指纹；风格和封面变更重新回验认可。

为已确认的试剪保留计划文件和 JSON 回执。计划至少覆盖本期源素材路径及区间、剪辑时轴、字幕词点、实际动效、字体、媒体层、配声、导出入口和可替换参数。回执中的路径相对于项目。

~~~json
{
  "video": "trial/试剪.mp4",
  "sha256": "实际视频 SHA-256",
  "styleRevision": "panel-build.json 按当前风格生成的 styleRevision",
  "review": {"decoded": true, "viewed": true, "listening": "只写实际听过的范围"},
  "renderEntry": "trial/实际可编辑工程或运行入口",
  "limitations": []
}
~~~

~~~text
python /path/to/workbench.py approve-panel ./新风格 --quote "用户明确认可面板的原话"
python /path/to/workbench.py handoff ./新风格 --trial trial/试剪.mp4 --plan trial/剪辑计划.json --receipt trial/验收.json --quote "用户明确认可此版试剪的原话"
~~~

这里交出的文件用于后续封装者检视输入槽、承接实现和独立换料测试。实际封包、跨设备复用和 Motion 发布另由下一阶段完成。未确认时保留可续做的状态。
