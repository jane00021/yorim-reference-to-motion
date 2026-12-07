"""Build a local reference-review workspace and bind its verified trial for handoff."""

import argparse
from base64 import b64encode
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import mimetypes
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import quote, unquote, urlsplit


ASSETS = Path(__file__).resolve().parents[1] / "assets"
PANEL = "风格拆解.html"
COVER = "封面工作台.html"
WORK = "style.json"
MANIFEST = "panel-build.json"
HANDOFF = "motion-handoff.json"
HANDOFF_NOTE = "Motion交接.md"
OUTLINE = (
    ("watch", "原片逐段对照", "补充实际观看时段与典型镜头的比较。"),
    ("subtitles", "字幕与屏幕注释", "从原片记录字号层级、文字读区，补适配样张。"),
    ("surfaces", "实拍、录屏与背景", "补纯底、原景和素材窗的实际例子。"),
    ("motion", "动效组", "补原片进退与可重建的动态样片。"),
    ("editing", "剪辑思路", "补每种排版在什么语句或观看任务里起作用。"),
    ("sound", "音效搭配", "补实际可听的提示声、同期与配乐关系。"),
    ("pilots", "实剪样片", "等用户审核面板后，收本期素材试剪约 30 秒。"),
    ("sound-library", "候选音效库", "有可使用的独立音源时再上传试听。"),
    ("covers", "封面与工作台", "可使用工作台试排；平台原封面以用户提供或可核来源为准。"),
    ("cover-content", "封面内容对标", "补真实对照编号、文案、结构与图文对应关系。"),
    ("cover-method", "封面方法", "从可复查的封面或画面抽出构图和文案方法。"),
    ("cover-copy-test", "封面试排", "本期文案与素材就绪后，挂可改的样稿。"),
    ("cover-final", "封面定稿与发布说明", "用户确认实际封面后，挂定稿与发布信息。"),
    ("feedback", "审改记录", "第一轮供用户审核，后续按其反馈修订。"),
    ("motion-entry", "后续 Motion 交接", "面板和真人试剪均获认可后，从这里继续。"),
)
CORE_EXCLUSIONS = {"pilots", "feedback", "motion-entry"}
ID = re.compile(r"[a-zA-Z][\w-]{0,59}\Z", re.ASCII)
COLOR = re.compile(r"#[0-9a-f]{3}(?:[0-9a-f]{3})?\Z", re.I)
FAMILY = re.compile(r"[\w -]{1,80}\Z")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def atomic(path, data):
    with NamedTemporaryFile(dir=path.parent, prefix=".workbench-", delete=False) as f:
        f.write(data.encode("utf-8"))
    Path(f.name).replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def object_digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def rel_file(project, value):
    if not isinstance(value, str) or "\\" in value or ":" in value:
        raise ValueError(f"使用项目内相对文件路径：{value}")
    rel = PurePosixPath(value)
    if rel.is_absolute() or ".." in rel.parts or value != rel.as_posix():
        raise ValueError(f"使用项目内相对文件路径：{value}")
    path = (project / value).resolve()
    if not path.is_relative_to(project) or not path.is_file():
        raise ValueError(f"项目内缺少文件：{value}")
    return path


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def inspect(path):
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)
    ]))
    streams = meta.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    if video is None:
        raise ValueError(f"无可观察的视频画面：{path.name}")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    raw_duration = video.get("duration")
    duration = float(raw_duration if raw_duration not in (None, "N/A") else meta["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"视频时长无法核实：{path.name}")
    return {
        "duration": round(duration, 4),
        "size": [video["width"], video["height"]],
        "fps": video.get("avg_frame_rate"),
        "videoCodec": video["codec_name"],
        "audioCodec": audio["codec_name"] if audio else None,
    }


def prepare_ref(project, original, index, info, sha):
    key = f"ref-{index:02}"
    proxy, sheet = f"media/{key}.mp4", f"evidence/{key}-sheet.jpg"
    ffmpeg("-i", original, "-map", "0:V:0", "-map", "0:a:0?", "-map_metadata", "-1",
           "-vf", "scale=trunc(min(720\\,iw)/2)*2:-2,setsar=1", "-c:v", "libx264", "-threads", 3,
           "-preset", "veryfast", "-crf", 20, "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-b:a", "128k", "-t", info["duration"], "-movflags", "+faststart", project / proxy)
    step = max(1, math.ceil(info["duration"] / 24))
    ffmpeg("-i", project / proxy, "-an", "-vf",
           f"fps=1/{step}:start_time=0:eof_action=pass,scale=174:232:force_original_aspect_ratio=decrease,"
           "pad=174:232:(ow-iw)/2:(oh-ih)/2:color=0x2c2523,tile=6x4:margin=4:padding=4:color=0x2c2523",
           "-frames:v", 1, "-threads", 1, "-q:v", 3, project / sheet)
    if not (project / sheet).is_file():
        ffmpeg("-i", project / proxy, "-frames:v", 1, "-threads", 1, project / sheet)
    source = {"id": key, "path": str(original), "sha256": sha, **info}
    view = {
        "id": key, "label": original.stem, "media": proxy, "sheet": sheet, "sheetStep": step,
        "duration": inspect(project / proxy)["duration"], "audio": info["audioCodec"] is not None,
        "reviewedScope": "",
    }
    return source, view


def register_references(args, project):
    adding = args.command == "add-reference"
    if adding:
        style = read(project / WORK)
        registry = read(project / "sources.json")
    else:
        if (project / WORK).exists():
            raise ValueError("已有风格项目，请执行 status 续做或用 add-reference 补片。")
        style = {
            "title": args.title or project.name,
            "summary": "按当前参考拆解。观察、适配和待验证项将在具体栏目更新。",
            "theme": {"accent": "#8a4d35", "paper": "#f3efe6", "ink": "#252019", "fonts": []},
            "references": [],
            "sections": {name: [] for name, _, _ in OUTLINE},
            "cover": {"lines": [], "background": "#ede3d7"},
        }
        registry = {"sources": [], "skipped": []}
    project.mkdir(parents=True, exist_ok=True)
    for folder in ("media", "evidence", "trial", "reviews"):
        (project / folder).mkdir(exist_ok=True)

    skipped = {row["name"]: row for row in registry["skipped"]}
    known = {row["sha256"] for row in registry["sources"]}
    before = len(known)
    with TemporaryDirectory(dir=project) as temp:
        stage = Path(temp)
        for folder in ("media", "evidence"):
            (stage / folder).mkdir()
        for candidate in args.references:
            try:
                original = candidate.resolve(strict=True)
                sha = digest(original)
                if sha not in known:
                    info = inspect(original)
                    source, view = prepare_ref(stage, original, len(style["references"]) + 1, info, sha)
                    for key in ("media", "sheet"):
                        (stage / view[key]).replace(project / view[key])
                    registry["sources"].append(source)
                    style["references"].append(view)
                    known.add(sha)
                skipped.pop(candidate.name, None)
            except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
                skipped[candidate.name] = {"name": candidate.name, "reason": str(exc)}
    if not known:
        raise ValueError("当前没有可播放的参考视频：" + "、".join(skipped))
    registry["skipped"] = list(skipped.values())
    style["pendingReferences"] = list(skipped)
    atomic(project / "sources.json", json_text(registry))
    atomic(project / WORK, json_text(style))
    build(project)
    print(f"本次添加 {len(known) - before} 条参考。先看片并填写 {project / WORK}。")


def capture(args, project):
    refs = {r["id"]: r for r in read(project / WORK)["references"]}
    ref = refs.get(args.ref)
    if not ref or not ID.fullmatch(args.name):
        raise ValueError("参考 ID 不存在，或证据名不是可用的简短英文 ID。")
    if not (0 <= args.time < ref["duration"]):
        raise ValueError("取证时点须在参考片内。")
    proxy = rel_file(project, ref["media"])
    if args.end is not None and not args.time < args.end <= ref["duration"] + 0.001:
        raise ValueError("截取结束时点须在源片内且晚于起点。")
    relative = f"evidence/{args.ref}-{args.name}" + (".mp4" if args.end is not None else ".png")
    target = project / relative
    if target.exists():
        raise ValueError("这个证据名已使用，请采用新版本名。")
    originals = read(project / "sources.json")["sources"] if (project / "sources.json").exists() else []
    registered = next((source for source in originals if source["id"] == args.ref), None)
    source = Path(registered["path"]) if registered else None
    original_available = source is not None and source.is_file() and digest(source) == registered["sha256"]
    media_source = source if original_available else proxy
    with TemporaryDirectory(dir=target.parent) as temp:
        staged = Path(temp) / target.name
        if args.end is None:
            ffmpeg("-ss", args.time, "-i", media_source, "-map", "0:V:0", "-an", "-frames:v", 1, "-threads", 1, staged)
        else:
            ffmpeg("-ss", args.time, "-i", media_source, "-t", args.end - args.time, "-map", "0:V:0",
                   "-map", "0:a:0?", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", 18,
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", staged)
            inspect(staged)
        if not staged.is_file() or staged.stat().st_size == 0:
            raise ValueError("该时点未导出有效画面，请核对原始时长。")
        staged.replace(target)
    observation = {"path": relative, "ref": args.ref, "start": args.time, "end": args.end,
                   "capturedFrom": "original" if original_available else "browser-proxy"}
    atomic(target.with_suffix(".capture.json"), json_text(observation))
    print(json_text(observation).strip())


def asset_paths(style, ids):
    paths = set()
    for ref in style["references"]:
        paths.update(ref[key] for key in ("media", "sheet") if ref.get(key))
    for font in style.get("theme", {}).get("fonts", []):
        if not FAMILY.fullmatch(font["family"]):
            raise ValueError("字体族名称不适合写入网页，请用可读别名。")
        paths.add(font["path"])
    if style.get("cover", {}).get("project"):
        paths.add(style["cover"]["project"])
    if style.get("cover", {}).get("image"):
        paths.add(style["cover"]["image"])
    for key in ids:
        for item in style["sections"].get(key, []):
            paths.update(m["path"] for m in item.get("media", []))
            if item.get("compare"):
                paths.update(item["compare"][part] for part in ("before", "after"))
    return paths


def validate_style(style):
    outline = {name for name, _, _ in OUTLINE}
    refs = {r["id"]: r["duration"] for r in style["references"]}
    if not refs or len(refs) != len(style["references"]):
        raise ValueError("应有至少一条唯一的可核对参考。")
    ids = {"review", "title", "nav", "main"} | outline | set(refs)
    entries = []
    for section, items in style["sections"].items():
        if section not in outline:
            raise ValueError(f"未知栏目：{section}")
        for item in items:
            key = item["id"]
            if not ID.fullmatch(key) or key in ids or not item["title"].strip():
                raise ValueError(f"栏目条目需要唯一 ID 和标题：{key}")
            ids.add(key)
            entries.append(item)
            for source in item.get("sources", []):
                ref = source["ref"]
                start, end = source["start"], source.get("end")
                if ref not in refs or not 0 <= start < refs[ref] or (end is not None and not start < end <= refs[ref] + 0.001):
                    raise ValueError(f"{key} 的参考时点超出源片：{source}")
            for item_media in item.get("media", []):
                if item_media["kind"] not in {"image", "video", "audio"}:
                    raise ValueError(f"{key} 的媒介类型无法播放。")
    for item in entries:
        for key in item.get("linkIds", []):
            if key not in ids:
                raise ValueError(f"同页证据 ID 不存在：{key}")


def inline(data):
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def cover_html(project, style):
    config = {**style.get("cover", {})}
    saved = config.pop("project", None)
    picture = config.pop("image", None)
    settings = None
    if saved:
        asset = rel_file(project, saved)
        value = asset.read_text(encoding="utf-8-sig")
        if asset.suffix.lower() == ".html":
            match = re.search(r'<script\b[^>]*\bid=["\']settings["\'][^>]*>(.*?)</script>', value, re.S | re.I)
            if not match:
                raise ValueError("可编辑封面 HTML 缺少保存的 settings。")
            value = match[1]
        settings = json.loads(value)
        if not isinstance(settings, dict) or not isinstance(settings.get("layers"), list) or not settings["layers"]:
            raise ValueError("封面项目缺少可编辑图层。")
        if any(not isinstance(x, str) or not re.match(r"^data:image/(png|jpe?g|webp|gif|avif);base64,", x)
               for x in settings.get("assets", {}).values()):
            raise ValueError("封面工程请以工作台保存的内嵌 PNG/JPG/WebP/GIF/AVIF 素材重开。")
    for key in ("primary", "emphasis", "stroke", "background"):
        if key in config and not COLOR.fullmatch(config[key]):
            raise ValueError(f"封面字段 {key} 需要十六进制颜色。")
    for key in ("font", "roundFont", "displayFont"):
        if key in config and not FAMILY.fullmatch(config[key]):
            raise ValueError(f"封面字段 {key} 需要一个字体族名称。")
    tmpl = (ASSETS / "cover.html").read_text(encoding="utf-8")
    def data_url(path):
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        return f"data:{mime};base64," + b64encode(path.read_bytes()).decode("ascii")
    if picture and settings is None:
        image = rel_file(project, picture)
        if image.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif"}:
            raise ValueError("封面试排底图需要浏览器可打开的位图。")
        config["image"] = data_url(image)
    fonts = [
        f'@font-face{{font-family:"{font["family"]}";src:url("{data_url(rel_file(project, font["path"]))}");'
        f'font-weight:{int(font.get("weight", 400))};font-display:swap}}'
        for font in style.get("theme", {}).get("fonts", [])
    ]
    return (tmpl.replace("@@COVER_PROJECT@@", inline(settings)).replace("@@COVER_STYLE@@", inline(config))
            .replace("<style>", "<style>\n" + "\n".join(fonts), 1))


def encode_path(path):
    return quote(path, safe="/")


def build(project, ready=None):
    style = read(project / WORK)
    validate_style(style)
    assets = asset_paths(style, style["sections"])
    hashes = {rel: digest(rel_file(project, rel)) for rel in sorted(assets)}
    core = dict(style)
    core["sections"] = {k: v for k, v in style["sections"].items() if k not in CORE_EXCLUSIONS}
    core_assets = asset_paths(style, core["sections"])
    revision = object_digest({
        "style": core, "assets": {rel: hashes[rel] for rel in sorted(core_assets)},
        "templates": {name: digest(ASSETS / name) for name in ("panel.html", "cover.html")},
    })
    bundle = object_digest({"styleRevision": revision, "style": style, "assets": hashes})
    if ready is None:
        ready = (project / HANDOFF).is_file() and read(project / HANDOFF).get("bundleRevision") == bundle
    view = {**style, "outline": OUTLINE, "styleRevision": revision, "bundleRevision": bundle, "handoffReady": ready}
    template = (ASSETS / "panel.html").read_text(encoding="utf-8")
    workbench = cover_html(project, style)
    atomic(project / COVER, workbench)
    atomic(project / PANEL, template.replace("@@DATA@@", inline(view)))
    manifest = {"schemaVersion": 1, "styleRevision": revision, "bundleRevision": bundle,
                "styleDataSha256": digest(project / WORK), "assets": hashes,
                "artifacts": {name: digest(project / name) for name in (PANEL, COVER)}}
    atomic(project / MANIFEST, json_text(manifest))
    return manifest


def verified_build(project):
    manifest = read(project / MANIFEST)
    expected = {**manifest["assets"], **manifest["artifacts"], WORK: manifest["styleDataSha256"]}
    if any(digest(rel_file(project, path)) != sha for path, sha in expected.items()):
        raise ValueError("页面或素材已变动，先重新 build，再审改对应版本。")
    return manifest


def review_path(project, manifest):
    return project / "reviews" / ("panel-" + manifest["styleRevision"][:16] + ".json")


def has_observations(style):
    watched = {row["id"] for row in style["references"] if row.get("reviewedScope", "").strip()}
    return any(item.get("observation") and any(source["ref"] in watched for source in item.get("sources", []))
               for key, items in style["sections"].items() if key not in CORE_EXCLUSIONS for item in items)


def approve(args, project):
    manifest = verified_build(project)
    if not has_observations(read(project / WORK)):
        raise ValueError("先补一项与实际已看原片和时码绑定的观察，再审核。")
    if not args.quote.strip():
        raise ValueError("提供用户对面板明确认可并授权试剪的原话。")
    receipt = {"styleRevision": manifest["styleRevision"], "bundleRevision": manifest["bundleRevision"],
               "files": manifest["artifacts"], "quote": args.quote.strip(), "source": args.source, "recordedAt": now()}
    target = review_path(project, manifest)
    if target.exists() and read(target)["quote"] == receipt["quote"] and read(target)["source"] == receipt["source"]:
        print(f"已记录认可：{target}")
        return
    if target.exists():
        old = read(target)
        atomic(target.with_name(target.stem + "-" + object_digest(old)[:10] + ".json"), json_text(old))
    atomic(target, json_text(receipt))
    print(f"面板认可已绑定：{target}")


def status(_args, project):
    if not (project / MANIFEST).is_file():
        print("没有已构建面板。")
        return
    manifest = verified_build(project)
    approved = review_path(project, manifest).is_file()
    handoff = project / HANDOFF
    done = False
    if handoff.is_file():
        data = read(handoff)
        if data.get("bundleRevision") == manifest["bundleRevision"]:
            done = all(digest(rel_file(project, data[key]["path"])) == data[key]["sha256"]
                       for key in ("trial", "editPlan", "trialReceipt", "renderEntry"))
            if not done:
                raise ValueError("试剪工程、计划或回执已变动，请重新核对交接版本。")
    stage = "draft-panel"
    if done:
        stage = "ready-for-motion"
    elif approved:
        stage = "trial-and-user-review"
    elif has_observations(read(project / WORK)):
        stage = "panel-user-review"
    print(json_text({"stage": stage,
                     "panel": PANEL, "cover": COVER, "styleRevision": manifest["styleRevision"],
                     "bundleRevision": manifest["bundleRevision"]}).strip())


def handoff(args, project):
    manifest = verified_build(project)
    target = review_path(project, manifest)
    if not target.is_file() or read(target)["styleRevision"] != manifest["styleRevision"]:
        raise ValueError("找不到本版面板的用户认可，先记录实际反馈。")
    trial = rel_file(project, args.trial)
    plan = rel_file(project, args.plan)
    receipt = rel_file(project, args.receipt)
    record = read(receipt)
    info = inspect(trial)
    trial_sha = digest(trial)
    if record.get("video") != args.trial or record.get("sha256") != trial_sha or record.get("styleRevision") != manifest["styleRevision"]:
        raise ValueError("试剪回执与当前视频或面板版本不对应。")
    review = record.get("review", {})
    if review.get("decoded") is not True or review.get("viewed") is not True:
        raise ValueError("交接前须实际解码和观看导出的试剪。")
    if info["audioCodec"] and not str(review.get("listening") or "").strip():
        raise ValueError("有声音的试剪须记录实际试听范围。")
    if info["videoCodec"] != "h264" or info["audioCodec"] not in {None, "aac"}:
        raise ValueError("审片需可浏览器播放的 H.264/AAC MP4。")
    if trial.suffix.lower() != ".mp4":
        raise ValueError("请用 MP4 编码供用户审阅。")
    if not args.quote.strip():
        raise ValueError("提供用户对本版试剪的明确认可原话。")
    entry = rel_file(project, record["renderEntry"])
    pilot_records = read(project / WORK)["sections"]["pilots"]
    if not any(m["path"] == args.trial and m["kind"] == "video" for row in pilot_records for m in row.get("media", [])):
        raise ValueError("将最终审看的试剪挂进 pilots 并重建面板，再交接。")
    ffmpeg("-xerror", "-i", trial, "-map", "0:v:0", "-map", "0:a:0?", "-f", "null", "-")
    manifest = build(project, ready=True)
    entry_info = {
        "schemaVersion": 1, "status": "ready-for-motion",
        "styleRevision": manifest["styleRevision"], "bundleRevision": manifest["bundleRevision"],
        "panel": PANEL, "coverWorkbench": COVER, "styleData": WORK, "panelBuild": MANIFEST,
        "sourceIndex": "sources.json" if (project / "sources.json").is_file() else None,
        "trial": {"path": args.trial, "sha256": trial_sha, **info},
        "editPlan": {"path": args.plan, "sha256": digest(plan)},
        "trialReceipt": {"path": args.receipt, "sha256": digest(receipt)},
        "renderEntry": {"path": record["renderEntry"], "sha256": digest(entry)},
        "panelApproval": target.relative_to(project).as_posix(),
        "trialApproval": {"quote": args.quote.strip(), "source": args.source, "recordedAt": now()},
        "limitations": record.get("limitations", []),
    }
    atomic(project / HANDOFF, json_text(entry_info))
    note = (
        "# Motion 交接\n\n当前面板和真人试剪已经过用户审核。\n\n"
        f"- [风格面板]({encode_path(PANEL)}) · [封面工作台]({encode_path(COVER)})\n"
        f"- [试剪]({encode_path(args.trial)}) · [剪辑计划]({encode_path(args.plan)})"
        f" · [实际回执]({encode_path(args.receipt)})\n"
        f"- [运行入口]({encode_path(record['renderEntry'])}) · [可读数据]({HANDOFF})\n\n"
        "后续封装从上述真实实现及绑定素材出发，核对可替换槽位，在独立工程验证，再按对应 Skill 制包。\n"
    )
    atomic(project / HANDOFF_NOTE, note)
    print(project / HANDOFF)


def serve(args, project):
    class Preview(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.respond(False)

        def do_GET(self):
            self.respond(True)

        def respond(self, body):
            if self.headers.get("Host") not in {f"127.0.0.1:{args.port}", f"localhost:{args.port}"}:
                return self.send_error(421)
            path = unquote(urlsplit(self.path).path).removeprefix("/") or PANEL
            manifest = read(project / MANIFEST)
            allowed = {PANEL, COVER, *manifest["assets"]}
            if (project / HANDOFF).is_file():
                handoff_data = read(project / HANDOFF)
                if handoff_data.get("bundleRevision") == manifest["bundleRevision"]:
                    allowed.update({HANDOFF, HANDOFF_NOTE})
                    allowed.update(handoff_data[key]["path"] for key in ("trial", "editPlan", "trialReceipt", "renderEntry"))
            if path not in allowed:
                return self.send_error(404)
            try:
                target = rel_file(project, path)
            except ValueError:
                return self.send_error(404)
            size = target.stat().st_size
            start, end, status_code = 0, size - 1, 200
            header = self.headers.get("Range")
            if header:
                span = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
                if not span or not any(span.groups()):
                    return self.send_error(416)
                first, last = span.groups()
                if first:
                    start = int(first)
                    end = min(end, int(last)) if last else end
                else:
                    start = max(0, size - int(last))
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                status_code = 206
            self.send_response(status_code)
            mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") else ""))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(end - start + 1))
            if status_code == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            if body:
                with target.open("rb") as source:
                    source.seek(start)
                    remaining = end - start + 1
                    try:
                        while remaining:
                            chunk = source.read(min(remaining, 256 * 1024))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        pass

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", args.port), Preview) as server:
        print(f"http://127.0.0.1:{args.port}/", flush=True)
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "add-reference", "capture", "build", "status", "serve", "approve-panel", "handoff"):
        command = commands.add_parser(name)
        command.add_argument("project", type=Path)
        if name in {"init", "add-reference"}:
            command.add_argument("references", type=Path, nargs="+")
            if name == "init":
                command.add_argument("--title")
        elif name == "capture":
            command.add_argument("ref")
            command.add_argument("time", type=float)
            command.add_argument("--end", type=float)
            command.add_argument("--name", required=True)
        elif name == "serve":
            command.add_argument("--port", type=int, default=62460)
        elif name in {"approve-panel", "handoff"}:
            command.add_argument("--quote", required=True)
            command.add_argument("--source", default="当前对话")
            if name == "handoff":
                for flag in ("trial", "plan", "receipt"):
                    command.add_argument("--" + flag, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    try:
        if args.command in {"init", "add-reference", "capture", "handoff"} and (not shutil.which("ffmpeg") or not shutil.which("ffprobe")):
            raise ValueError("运行此步骤需要可调用的 ffmpeg 和 ffprobe。")
        if args.command == "build":
            result = build(project)
            print(project / PANEL)
            print(result["styleRevision"])
        else:
            {"init": register_references, "add-reference": register_references, "capture": capture,
             "serve": serve, "approve-panel": approve,
             "handoff": handoff, "status": status}[args.command](args, project)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
