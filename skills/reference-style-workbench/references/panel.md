# 面板与证据字段

Yorim 实例提供栏目和验收方式。文字、画面和音色来自本轮对标及用户选择，各风格独立。

| 数据 ID | 审核内容 |
| --- | --- |
| watch | 可播原片、已看范围、源时间跳点、代表帧与共性或差异。 |
| subtitles | 主字幕、强调、辅助标题、卡片题、说明和小注；字体或待核、字重、尺寸基准、字距、轮廓、阴影、底框和位置。用浅深底、竖屏实景看读字效果。 |
| surfaces | 原景、压暗/虚化实拍、录屏及独立背景、纹理、黑场。标出真实素材与后期处理。 |
| motion | 画面组和辅助字幕的原片证据、动态重建、人物素材层级、进/稳/退、用途、换料限制。 |
| editing | 真人、举证、跟操作、结果全貌、比较、图解与回真人的使用时机。每类给原片时点和前后镜头。 |
| sound、sound-library | 人声/同期/BGM/音效的职责，发声或留白、词点与动作。实际音效可试听和勾选，同步新旧试听和已核范围。 |
| covers | 原封面、人物/场景、字号层级、分色、证据、平台比例及封面工作台。 |
| cover-content、cover-method | 按原图编号拆标题结构、观众收获、入口钩子和首屏看点。翻译与创作提案附来源。 |
| cover-copy-test、cover-final | 例排与已认可版分开，有真实素材和文案后回挂项目与 PNG。一条视频的帧不当作已知平台封面。 |
| pilots、feedback、motion-entry | 实际试剪、最新反馈及当前进度，挂可执行入口与交接，随阶段补齐。 |

## 从原片写到可复用规则

1. 按每条对标的内容顺序看完，圈出观众正在看或听的对象。用时间段给每次从真人切到举证、操作、结果或图解的选择定位。比对重复样式的适用情形，再用一个变体或例外说明使用边界。
2. 字幕从实际帧记录画布基准、字高、锚点、安全区和浅深底变化。显著动效取起、稳、退及关键中间帧，记录参与层、遮挡、时间和可替换内容。适配样片使用自有或有权使用的素材，回挂实际渲染成品。
3. 逐项听主讲、背景、界面同期和短音。将短音与语气/动作的起势、就位或留白对应到真实时间。能辨出动作而无法分离曲目或音效时，在原片时间上试听并注明。独立音效库收能合法复用的候选，修订时用同一段做新旧试听。
4. 每个可核封面分别写主标题、辅助短句、人物/物件/成果各自的作用，以及标题承诺能否在首屏找到证据。先保留事实和译文，再写可以换主题的句式及版式。用户另给实际封面时可以确认比例，试排与出版定稿分别记录。发布说明沿用作者要求，可根据实际口播写简短总结。
5. 反馈按栏目及实际发生时段记录。每条逐一核原样、改因、改后结果以及是否属于同类情况。字幕或构图有同类镜头时一并复看。保留用户最后采用的样式、封面工程和所选音效。

## 数据填写

- `title`、`summary` 写实际项目；`theme` 可设 `accent/paper/ink`（十六进制颜色），`fonts:[{family,path,weight}]` 可载入项目内获许可的字体文件。说明移动端等限制。未核对字号、字形或材质就写待核。
- `references` 由初始化生成。可补 `label`、`url`、`reviewedScope`。接触表是定位用图，看片与听声另做。
- `sections.<ID>` 是条目数组。每条含唯一 `id` 与 `title`，可补 `status,observation,application,limits`，以及跟源片绑定的 `sources:[{"ref":"ref-01","start":1.2,"end":3.5}]`。静帧/样片用 `media:[{"kind":"image|video|audio","path":"evidence/…","label":"说明"}]`。用 `linkIds` 跳到同页其他证据。可在项目根的 media、evidence、trial 放所需本地文件。
- `sample` 可示意文字样式，支持 `text, fill, background, family, weight, size, spacing, stroke, strokeWidth, shadowOpacity, shadowBlur, shadowX, shadowY`。大小和位移以样张 CSS 像素计，阴影浓度以百分比计。作者可在线试调，跟反馈 JSON 一起保存。动效用真实编码另看。没有中文原版时写中文适配。
- `compare` 支持 `{before,after,kind,start,points:[{time,label}]}`，两文件用相同片内时钟。默认视频对照，单独音频用 `"kind":"audio"`。`selectable:true` 让候选音效可勾选。审核时可导出反馈 JSON，Agent 逐项写回源数据和受影响的版面。
- `cover` 支持 `background,primary,emphasis,stroke,font,roundFont,displayFont,lines`。用 `cover.image` 可放项目内原帧做有标注的试排底图。3:4 工作台可改字、图层、裁区、描边、虚化和导出 PNG。图标可导入位图或 SVG，表情可用本机系统字形。用户保存的可编辑 HTML/JSON 放项目内，在 `cover.project` 绑定。其他平台尺寸以本期明确目标适配。
- 原始对标音轨只在观察区使用。发给别人时依据实际授权决定可分发参考片、字体、声音和图片。

~~~text
python /path/to/workbench.py init ./新风格 ./对标A.mp4 ./对标B.mp4
python /path/to/workbench.py add-reference ./新风格 ./补给的对标C.mp4
python /path/to/workbench.py capture ./新风格 ref-01 2.40 --end 5.10 --name title-in
python /path/to/workbench.py build ./新风格
python /path/to/workbench.py serve ./新风格 --port 62460
~~~
