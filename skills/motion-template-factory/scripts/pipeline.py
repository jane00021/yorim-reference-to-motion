"""Evidence-bound, resumable Motion template authoring workflow (stdlib only)."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
import uuid
import zipfile

SKILL = Path(__file__).resolve().parents[1]
IGNORED = {".git", "node_modules", "__pycache__", ".venv"}


class GateError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise GateError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def inside(path, root):
    return path.resolve().is_relative_to(root.resolve())


def local(project, value, external=False):
    require(isinstance(value, str) and value.strip(), "Evidence path is empty")
    path = Path(value)
    if not path.is_absolute():
        path = project / path
    require(not path.is_symlink() and not path.is_junction(), f"Linked evidence is not immutable: {path}")
    require(external or inside(path, project), f"Evidence must be inside project: {value}")
    require(path.exists(), f"Missing evidence: {path}")
    return path.resolve()


def display(path, project):
    return path.relative_to(project).as_posix() if inside(path, project) else path.as_posix()


def snapshot(path):
    path = Path(path)
    require(not path.is_symlink() and not path.is_junction(), f"Linked evidence is not immutable: {path}")
    if path.is_file():
        require(path.stat().st_size > 0, f"Empty evidence: {path}")
        return {"kind": "file", "sha256": digest(path), "bytes": path.stat().st_size}
    require(path.is_dir(), f"Not a file/directory: {path}")
    records = []
    def walk(folder):
        for item in sorted(folder.iterdir(), key=lambda p: p.name):
            if item.name in IGNORED:
                continue
            require(not item.is_symlink() and not item.is_junction(), f"Linked evidence: {item}")
            if item.is_dir():
                walk(item)
            elif item.is_file():
                records.append([item.relative_to(path).as_posix(), digest(item), item.stat().st_size])
    walk(path)
    require(records, f"Empty evidence directory: {path}")
    return {"kind": "directory", "sha256": hashlib.sha256(canonical(records)).hexdigest(), "files": records}


def spec(project):
    return read(project / ".pipeline" / "workflow.json")


def applicable(project, stage):
    config = read(project / "project.json")
    result = []
    for lesson in read(project / "lessons.json"):
        if stage not in lesson["stages"]:
            continue
        if lesson["scope"] == "style" and lesson.get("target") != config["style_id"]:
            continue
        if lesson["scope"] == "episode":
            continue
        result.append(lesson)
    return result


def lesson_basis(project, stage):
    return hashlib.sha256(canonical(applicable(project, stage))).hexdigest()


@contextmanager
def locked(project):
    path = project / ".pipeline" / "writer.lock"
    require(path.parent.is_dir(), "Not initialized; run init first")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise GateError(f"Another writer or interrupted process owns {path}. Inspect its PID; remove only this lock after confirming the process stopped.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"pid": os.getpid(), "started": now()}, stream)
        yield
    finally:
        path.unlink(missing_ok=True)


def event(state, kind, **details):
    state["history"].append({"at": now(), "event": kind, **details})


def invalidate(state, start, reason):
    for stage in state["stages"][start:]:
        if stage.get("receipt"):
            stage.setdefault("prior_receipts", []).append(stage["receipt"])
        stage.pop("receipt", None)
        stage.pop("receipt_sha256", None)
        stage["status"] = "pending"
    state["blocker"] = None
    event(state, "invalidate", stage=state["stages"][start]["id"], reason=reason)


def audit(project, state):
    for index, stage in enumerate(state["stages"]):
        if stage["status"] != "passed":
            break
        try:
            require(stage.get("receipt_sha256") == digest(project / stage["receipt"]), "receipt changed")
            receipt = read(project / stage["receipt"])
            harness_path = project / ".pipeline" / "harness.json"
            require(receipt.get("harness_sha256") == (digest(harness_path) if harness_path.is_file() else None), "harness contract changed")
            require(receipt["workflow_sha256"] == digest(project / ".pipeline" / "workflow.json"), "workflow contract changed")
            require(receipt["project_sha256"] == digest(project / "project.json"), "project contract changed")
            require(receipt["lesson_basis"] == lesson_basis(project, stage["id"]), "applicable lessons changed")
            for artifact in receipt["tracked"]:
                path = local(project, artifact["path"], external=artifact.get("external", False))
                require(snapshot(path) == artifact["snapshot"], f"changed evidence: {artifact['path']}")
        except (GateError, OSError, ValueError, KeyError) as exc:
            invalidate(state, index, str(exc))
            return str(exc)
    return None


def current(state):
    return next((s for s in state["stages"] if s["status"] != "passed"), None)


def save(project, state):
    state["updated_at"] = now()
    atomic(project / ".pipeline" / "state.json", state)
    stage = current(state)
    script = SKILL / "scripts" / "pipeline.py"
    lines = ["# 跨软件接续", "", f"项目：{project}", f"状态：{stage['id'] if stage else 'COMPLETE'}", "",
             "先读项目目录中的 SKILL.md，再执行 status；不要从聊天里的完成声明恢复。", "",
             f'python "{script}" status --project "{project}"', ""]
    if stage:
        definition = next(s for s in spec(project)["stages"] if s["id"] == stage["id"])
        lines += [f"唯一下一节点：{definition['title']}", f"目标：{definition['outcome']}", "",
                  f'python "{script}" next --project "{project}"', ""]
    else:
        lines += ["所有节点的文件门禁已通过；审美、用户认可及平台范围以实际 review 和 release-receipt 为准。", ""]
    if state.get("blocker"):
        lines += ["当前缺项：" + state["blocker"], ""]
    lines += ["已通过：" + ", ".join(s["id"] for s in state["stages"] if s["status"] == "passed"), "",
              "每次只允许一个客户端写本项目；新作品另建实例。原片、正式模板和历史证据保留。", ""]
    temporary = project / ".HANDOFF.tmp"
    temporary.write_text("\n".join(lines), encoding="utf-8")
    os.replace(temporary, project / "HANDOFF.md")


def probe_media(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    require(result.returncode == 0, f"ffprobe failed: {path}: {result.stderr[:300]}")
    data = json.loads(result.stdout)
    require(float(data["format"].get("duration", 0)) > 0, f"No media duration: {path}")
    return data


def safe_member(value):
    require(isinstance(value, str) and value and "\\" not in value and ":" not in value, f"Invalid archive path: {value}")
    p = PurePosixPath(value)
    require(not p.is_absolute() and ".." not in p.parts, f"Archive path escapes root: {value}")
    return value


def check_package(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate archive members")
        for name in names:
            safe_member(name)
        require("motion.json" in names, "Author package must contain root motion.json")
        require(archive.getinfo("motion.json").file_size < 2_000_000, "Oversized manifest")
        manifest = json.loads(archive.read("motion.json"))
        require(manifest.get("format") == "motiongit-template", "Not an author MotionGit package")
        for key, field in [("runtime", "entry"), ("runtime", "dependencyLock"), ("parameters", "schema"),
                           ("assets", "manifest"), ("ai", "entry"), ("ai", "guide"), ("license", "file")]:
            member = safe_member(manifest.get(key, {}).get(field))
            require(member in names, f"Manifest target absent: {member}")
        require(safe_member(manifest.get("integrity")) in names, "Missing integrity target")
        require(manifest.get("template", {}).get("id") and manifest["template"].get("version"), "Missing template identity")
        for name in names:
            lower = name.lower()
            require(not any(part in {"personal", "node_modules", ".git", ".venv"} for part in PurePosixPath(lower).parts), f"Non-author content: {name}")
            require(PurePosixPath(lower).name not in {".env", "motiongit.key.json", "agents.md", "claude.md", ".cursorrules"}, f"Unwanted author package entry: {name}")
    return manifest


def package_hashes(path):
    result = {}
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            safe_member(info.filename)
            if info.is_dir():
                continue
            hasher = hashlib.sha256()
            with archive.open(info) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    hasher.update(chunk)
            result[info.filename] = hasher.hexdigest()
    return result


def check_extracted_source(package, source):
    require(source.is_dir(), "Packaged/extracted source must be a directory")
    hashes = package_hashes(package)
    for name, expected in hashes.items():
        target = source / name
        require(inside(target, source) and target.is_file(), f"Packaged source file absent: {name}")
        require(not target.is_symlink() and digest(target) == expected, f"Packaged source differs from archive: {name}")
    return hashes


def stage_artifacts(project, state, stage_id):
    stage = next(s for s in state["stages"] if s["id"] == stage_id)
    receipt = read(project / stage["receipt"])
    return receipt["artifacts"]


def by_role(artifacts, role):
    return [a for a in artifacts if a["role"] == role]


def validate_domain(project, state, report, artifacts):
    """Validate traceability claims; semantic/viewing judgments remain the executor's responsibility."""
    stage = report["stage"]
    config = read(project / "project.json")
    linked = []
    def one(role):
        found = by_role(artifacts, role)
        require(len(found) == 1, f"Exactly one {role} artifact required")
        return local(project, found[0]["path"], found[0].get("external", False))
    def link(value):
        path = local(project, value)
        linked.append({"role": "linked-evidence", "path": display(path, project)})
        return path
    if stage == "00-intake":
        declared = {Path(p).resolve() for p in config["references"]}
        provided = {local(project, a["path"], True) for a in by_role(artifacts, "source-video")}
        require(declared and declared == provided, "Reference inputs must match project.json exactly")
        metadata = read(one("source-probe"))
        rows = {Path(r["path"]).resolve(): r for r in metadata["files"]}
        require(declared == set(rows), "Probe source coverage mismatch")
        for path in declared:
            row = rows[path]
            require(row["sha256"] == digest(path), "Probe binds old reference bytes")
            require(float(row["probe"]["format"]["duration"]) > 0, "Missing source duration")
            require(any(s["codec_type"] == "video" for s in row["probe"]["streams"]), "Reference has no video")
    if stage == "01-observe":
        catalog = read(one("group-catalog"))
        require(catalog.get("groups"), "Empty group catalog")
        ids = [g["id"] for g in catalog["groups"]]
        require(len(ids) == len(set(ids)), "Duplicate observed group ids")
        source_paths = {Path(p).resolve() for p in config["references"]}
        for group in catalog["groups"]:
            for field in ("family", "purpose", "relation", "carrier", "context_before", "context_after", "sound"):
                require(group.get(field), f"{group['id']}: missing {field}")
            require(group.get("sources"), f"{group['id']}: no source")
            for source in group["sources"]:
                require(Path(source["video"]).resolve() in source_paths, "Unregistered group source")
                start, end = source["start"], source["end"]
                require(isinstance(start, (int, float)) and isinstance(end, (int, float)) and 0 <= start < end, "Invalid source interval")
                link(source["clip"])
                require(len(source["frames"]) >= 3, "Need entry, process and settled/exit source frames")
                for frame in source["frames"]:
                    require(start <= frame["time"] <= end, "Frame outside source clip interval")
                    link(frame["path"])
            phases = group.get("action_phases", [])
            require([p["phase"] for p in phases] == ["enter", "progress", "hold", "exit"], "Describe complete ordered action phases; explicit direct-cut exit is valid")
            require(all(p.get("observed") for p in phases), "Separate observed mechanism from suggested parameters")
    if stage == "03-library":
        catalog = read(one("library-catalog"))
        prior = stage_artifacts(project, state, "01-observe")
        observed = read(local(project, by_role(prior, "group-catalog")[0]["path"]))
        groups = catalog.get("groups", [])
        group_ids = [g["id"] for g in groups]
        require(len(group_ids) == len(set(group_ids)), "Duplicate library groups")
        required_ids = {g["id"] for g in observed["groups"]} - set(config["scope"]["excluded_groups"])
        require(required_ids <= set(group_ids), "Observed groups silently omitted from executable library")
        runtime_root = one("runtime-source")
        require(runtime_root.is_dir(), "runtime-source must be an editable directory")
        for group in groups:
            require(group.get("status") in {"parameterized", "new-content-verified"}, f"{group['id']}: archive/mock status is not executable completion")
            contract_path = link(group["contract"])
            contract = read(contract_path)
            for field in ("inputs", "invariants", "action_phases", "layouts", "entry"):
                require(contract.get(field), f"Missing group contract {field}")
            entry = (contract_path.parent / contract["entry"]).resolve()
            require(inside(entry, runtime_root), "Group entry must be in runtime-source")
            link(display(entry, project))
            for layout in config["layouts"]:
                require(layout in contract["layouts"], f"{group['id']}: unsupported requested layout {layout}")
                for kind in ("replay", "changed-content"):
                    matches = [t for t in group.get("tests", []) if t["layout"] == layout and t["kind"] == kind]
                    require(matches, f"{group['id']}: missing {kind} test for {layout}")
                    for test in matches:
                        link(test["video"])
                        review = read(link(test["review"]))
                        require(review.get("passed") is True and review.get("findings"), "Unit review missing actual findings")
                        require(review.get("video_sha256") == digest(local(project, test["video"])), "Unit review binds wrong video")
    if stage == "04-trial":
        data = read(one("trial-input"))
        voice = link(data["voice"])
        require(data["voice_sha256"] == digest(voice), "Trial voice SHA mismatch")
        require(digest(voice) not in {digest(Path(p)) for p in config["references"]}, "Original reference is not a fresh-content trial")
        if config["scope"]["presenter"]:
            presenter = link(data["presenter_video"])
            require(data.get("presenter_kind") == "real-input", "Actual new presenter required for requested real-presenter scope")
            require(digest(presenter) not in {digest(Path(p)) for p in config["references"]}, "Reference presenter is not replacement validation")
        words = read(one("word-evidence"))
        require(words.get("voice_sha256") == digest(voice), "Word evidence binds wrong voice")
        require(words.get("method") in {"asr-corrected", "forced-alignment-reviewed", "local-listening-reviewed"}, "Interpolation/energy alone is not word timing evidence")
        require(words.get("clock") == "voice-file-seconds", "Word evidence clock must be voice-file-seconds")
        previous = -1.0
        require(words.get("words"), "No actual word evidence")
        duration = float(probe_media(voice)["format"]["duration"])
        for word in words["words"]:
            require(word.get("text") and 0 <= word["start"] <= word["end"] <= duration + 0.15, "Invalid word timing")
            require(word["start"] >= previous, "Word evidence order changed")
            previous = word["start"]
    if stage in {"05-encoded", "07-cleanroom"}:
        matrix = read(one("layout-matrix"))
        rows = matrix.get("layouts", [])
        require({r["layout"] for r in rows} == set(config["layouts"]) and len(rows) == len(config["layouts"]), "Layout evidence coverage mismatch")
        for row in rows:
            video = link(row["video"])
            require(row["sha256"] == digest(video), "Layout evidence binds old encoding")
            review = read(link(row["review"]))
            require(review.get("video_sha256") == digest(video), "Encoded review binds different video")
            require(review.get("continuous_viewing") is True and review.get("listening") is True and review.get("findings"), "Actual continuous viewing and listening are required; do not fabricate completion")
        if stage == "07-cleanroom":
            receipt = read(one("cleanroom-review"))
            package = by_role(stage_artifacts(project, state, "06-package"), "motion-package")[0]
            require(receipt["package_sha256"] == digest(local(project, package["path"])), "Cleanroom used wrong package")
            check_extracted_source(local(project, package["path"]), one("cleanroom-source"))
            require(receipt.get("only_package_entry") is True and receipt.get("hidden_author_dependencies") == [], "Cleanroom still depends on author project")
            old_input = by_role(stage_artifacts(project, state, "04-trial"), "trial-input")[0]
            old_voice = read(local(project, old_input["path"]))["voice_sha256"]
            new_input = read(one("cleanroom-input"))
            fresh_voice = link(new_input["voice"])
            require(new_input["voice_sha256"] == digest(fresh_voice) and digest(fresh_voice) != old_voice, "Cleanroom requires a second independent input")
            require(digest(fresh_voice) not in {digest(Path(p)) for p in config["references"]}, "Cleanroom reused reference content")
            if config["scope"]["presenter"]:
                presenter = link(new_input["presenter_video"])
                require(new_input.get("presenter_kind") == "real-input", "Cleanroom requires actual replacement presenter")
                old_data = read(local(project, old_input["path"]))
                old_presenter = local(project, old_data["presenter_video"])
                require(digest(presenter) != digest(old_presenter), "Cleanroom presenter must be a second input recording")
            require({"defaults", "changed-content", "long-text", "item-count", "relocated-path"} <= set(receipt.get("tested_cases", [])), "Missing cleanroom capacity/path tests")
    if stage == "06-package":
        package = one("motion-package")
        require(package.suffix == ".motion", "Expected .motion author package")
        manifest = check_package(package)
        hashes = check_extracted_source(package, one("portable-source"))
        require(manifest["template"]["id"] == config["style_id"], "Template id differs from project")
        library_artifacts = stage_artifacts(project, state, "03-library")
        library = read(local(project, by_role(library_artifacts, "library-catalog")[0]["path"]))
        for group in library["groups"]:
            contract_path = local(project, group["contract"])
            contract = read(contract_path)
            entry = (contract_path.parent / contract["entry"]).resolve()
            require(digest(entry) in set(hashes.values()), f"Runtime group source omitted or changed in package: {group['id']}")
        packaging = read(one("packaging-report"))
        require(packaging.get("package_sha256") == digest(package), "Packaging report SHA mismatch")
        for name in ("scan", "pack", "inspect"):
            check = packaging.get(name, {})
            require(check.get("exit_code") == 0 and check.get("command") and check.get("tool_sha256"), f"No actual {name} tool result")
            link(check["log"])
    if stage == "08-release":
        release = read(one("release-receipt"))
        package = one("release-package")
        original = by_role(stage_artifacts(project, state, "06-package"), "motion-package")[0]
        require(digest(package) == digest(local(project, original["path"])) == release.get("package_sha256"), "Released package differs from cleanroom-tested package")
        manifest = check_package(package)
        require(release.get("template_id") == manifest["template"]["id"] and release.get("version") == manifest["template"]["version"], "Release identity mismatch")
        require(release.get("layouts") == config["layouts"] and release.get("presenter_verified") == config["scope"]["presenter"], "Release scope differs from verified project scope")
        require(release.get("verification_scope") and release.get("limitations") is not None, "Release must state actual verification scope and limits")
    return linked


def validate_report(project, state, report_path, preparing_review=False):
    report = read(report_path)
    active = current(state)
    require(active is not None, "Project already completed")
    require(report.get("stage") == active["id"], f"No skipping: expected {active['id']}")
    definition = next(s for s in spec(project)["stages"] if s["id"] == active["id"])
    require(report.get("unresolved") == [], "Unresolved findings cannot pass")
    artifacts = report.get("artifacts", [])
    require(isinstance(artifacts, list) and artifacts, "No artifacts")
    roles = {a["role"] for a in artifacts}
    require(set(definition["roles"]) <= roles, "Required roles absent: " + ", ".join(set(definition["roles"]) - roles))
    for artifact in artifacts:
        artifact["external"] = active["id"] == "00-intake" and artifact["role"] == "source-video"
        path = local(project, artifact["path"], artifact["external"])
        require(not inside(project / ".pipeline", path) if path.is_dir() else True, "Cannot snapshot entire project or .pipeline")
        require(not inside(path, project / ".pipeline"), "State/receipts cannot serve as workflow evidence")
    paths = {local(project, a["path"], a["external"]) for a in artifacts}
    checks = report.get("checks", [])
    require(len(checks) == len({c["id"] for c in checks}), "Duplicate check ids")
    indexed = {c["id"]: c for c in checks}
    for expected in definition["checks"]:
        require(expected["id"] in indexed, f"Missing check: {expected['id']}")
        check = indexed[expected["id"]]
        require(check.get("passed") is True, f"Check has not passed: {check['id']}")
        require(check.get("method") in expected["methods"], f"Wrong observation method: {check['id']}")
        require(isinstance(check.get("finding"), str) and len(check["finding"].strip()) >= 8, "Describe actual observations, not a bare passed flag")
        require(check.get("evidence"), f"No evidence for {check['id']}")
        for value in check["evidence"]:
            require(local(project, value, active["id"] == "00-intake") in paths, "Check evidence must name a declared artifact")
    require(all(c.get("passed") is True for c in checks), "A failed extra check cannot be hidden")
    lessons = {l["id"] for l in applicable(project, active["id"])}
    require(lessons <= set(report.get("applied_lessons", [])), "Read and apply all listed lessons before acceptance")
    linked = validate_domain(project, state, report, artifacts)
    tracked = artifacts + linked + [{"role": "gate-report", "path": display(report_path, project)}]
    seen, records = set(), []
    for item in tracked:
        path = local(project, item["path"], item.get("external", False))
        if path in seen:
            continue
        seen.add(path)
        records.append({**item, "path": display(path, project), "snapshot": snapshot(path)})
    import harness
    records = harness.enforce(project, state, report, artifacts, records, preparing_review=preparing_review)
    return report, artifacts, records


def initialize(args):
    project = args.project.resolve()
    require(not project.exists() or not any(project.iterdir()), "Initialize only an empty/new project; existing work is never overwritten")
    references = [str(Path(p).resolve()) for p in args.reference]
    for path in references:
        require(Path(path).is_file(), f"Reference missing: {path}")
    project.mkdir(parents=True, exist_ok=True)
    (project / ".pipeline").mkdir()
    shutil.copyfile(SKILL / "workflow.json", project / ".pipeline" / "workflow.json")
    shutil.copyfile(SKILL / "harness-policy.json", project / ".pipeline" / "harness.json")
    atomic(project / "project.json", {"schema": 1, "name": args.name, "style_id": args.style_id,
           "layouts": args.layouts, "references": references, "scope": {"presenter": not args.no_presenter, "excluded_groups": []},
           "created_at": now(), "authoring_clients": [], "source_mode": "reference-reconstruction"})
    atomic(project / "lessons.json", read(SKILL / "lessons.json"))
    atomic(project / "toolchain.json", {"skill_directory": SKILL.as_posix(), "workflow_sha256": digest(SKILL / "workflow.json"),
           "runner_sha256": digest(Path(__file__)), "python": sys.version, "platform": sys.platform})
    (project / "SKILL.md").write_text((SKILL / "references" / "project-entry.md").read_text(encoding="utf-8"), encoding="utf-8")
    state = {"schema": 1, "created_at": now(), "stages": [{"id": s["id"], "status": "pending"} for s in spec(project)["stages"]], "history": [], "blocker": None}
    event(state, "initialized", name=args.name)
    save(project, state)
    return {"project": str(project), "next": current(state)["id"], "handoff": str(project / "HANDOFF.md")}


def run(args):
    if args.command == "init":
        return initialize(args)
    project = args.project.resolve()
    with locked(project):
        state = read(project / ".pipeline" / "state.json")
        stale = audit(project, state)
        save(project, state)
        if args.command in {"doctor", "dispatch", "preflight", "review-packet", "record-review", "upgrade-harness"}:
            import harness
            if args.command == "doctor":
                return harness.doctor(project)
            if args.command == "dispatch":
                return harness.dispatch(project, state, focus=args.focus)
            if args.command == "upgrade-harness":
                return harness.upgrade(project, state)
            if args.command in {"preflight", "review-packet"}:
                path = local(project, args.report)
                return harness.preflight(project, state, path) if args.command == "preflight" else harness.review_packet(project, state, path)
            return harness.record_review(project, state, local(project, args.packet), local(project, args.assessment))
        if args.command == "status":
            harness_path = project / ".pipeline" / "harness.json"
            return {"current": current(state), "stages": state["stages"], "blocker": state.get("blocker"), "invalidated": stale,
                    "harness_version": read(harness_path)["version"] if harness_path.is_file() else "legacy-1.0"}
        if args.command == "next":
            stage = current(state)
            require(stage is not None, "All stages complete")
            definition = next(s for s in spec(project)["stages"] if s["id"] == stage["id"])
            path = project / "reports" / (stage["id"] + "." + uuid.uuid4().hex[:8] + ".json")
            template = {"stage": stage["id"], "unresolved": ["待执行和检查；不能直接接受此草稿"],
                        "artifacts": [{"role": role, "path": ""} for role in definition["roles"]],
                        "checks": [{"id": c["id"], "passed": False, "method": "", "finding": "", "evidence": []} for c in definition["checks"]],
                        "applied_lessons": [], "notes": ""}
            atomic(path, template)
            stage["status"] = "active"
            event(state, "work-request", stage=stage["id"], report=display(path, project))
            save(project, state)
            import harness
            work = harness.dispatch(project, state, report_path=path)
            return {"stage": definition, "report_to_complete": str(path), "required_lessons": applicable(project, stage["id"]), **work}
        if args.command == "accept":
            path = local(project, args.report)
            report, artifacts, tracked = validate_report(project, state, path)
            active = current(state)
            receipt_path = project / ".pipeline" / "receipts" / (active["id"] + "." + uuid.uuid4().hex + ".json")
            prior = [{"stage": s["id"], "receipt_sha256": digest(project / s["receipt"])} for s in state["stages"] if s["status"] == "passed"]
            atomic(receipt_path, {"stage": active["id"], "accepted_at": now(), "artifacts": artifacts, "tracked": tracked,
                   "project_sha256": digest(project / "project.json"), "lesson_basis": lesson_basis(project, active["id"]),
                   "upstream_receipts": prior, "runner_sha256": digest(Path(__file__)),
                   "workflow_sha256": digest(project / ".pipeline" / "workflow.json"),
                   "harness_sha256": digest(project / ".pipeline" / "harness.json") if (project / ".pipeline" / "harness.json").is_file() else None})
            active.update(status="passed", receipt=display(receipt_path, project), receipt_sha256=digest(receipt_path))
            state["blocker"] = None
            event(state, "accepted", stage=active["id"], receipt=display(receipt_path, project))
            save(project, state)
            return {"accepted": active["id"], "next": current(state)["id"] if current(state) else "COMPLETE"}
        if args.command == "reopen":
            indices = {s["id"]: i for i, s in enumerate(state["stages"])}
            require(args.stage in indices, "Unknown stage")
            index = indices[args.stage]
            require(any(s["status"] != "pending" for s in state["stages"][index:]), "Cannot jump forward by reopening an untouched stage")
            invalidate(state, index, args.reason)
            save(project, state)
            return {"reopened": args.stage, "reason": args.reason}
        if args.command == "block":
            require(current(state) is not None, "Completed project cannot be blocked")
            state["blocker"] = args.reason
            event(state, "needs-input-or-capability", reason=args.reason)
            save(project, state)
            return {"stage": current(state)["id"], "missing": args.reason}
        if args.command == "add-reference":
            require(state["stages"][0]["status"] != "passed", "Reopen 00-intake before changing references")
            path = Path(args.path).resolve()
            require(path.is_file(), "Reference file not found")
            config = read(project / "project.json")
            require(str(path) not in config["references"], "Reference already registered")
            config["references"].append(str(path))
            atomic(project / "project.json", config)
            event(state, "reference-added", path=str(path))
            save(project, state)
            return {"reference_added": str(path)}
        if args.command == "probe":
            config = read(project / "project.json")
            require(config["references"], "No references yet")
            output = project / "artifacts" / "00-intake" / ("source-probe." + uuid.uuid4().hex[:8] + ".json")
            data = {"created_at": now(), "method": "ffprobe", "files": []}
            for value in config["references"]:
                path = Path(value)
                data["files"].append({"path": str(path), "sha256": digest(path), "probe": probe_media(path)})
            atomic(output, data)
            return {"source_probe": str(output)}
        if args.command == "feedback":
            path = local(project, args.file)
            item = read(path)
            for key in ("id", "scope", "stages", "symptom", "rule", "source"):
                require(item.get(key), f"Feedback missing {key}")
            require(item["scope"] in {"workflow", "style", "group", "episode"}, "Unknown feedback scope")
            require(item["scope"] == "workflow" or item.get("target"), "Scoped feedback needs target")
            indices = {s["id"]: i for i, s in enumerate(state["stages"])}
            require(all(s in indices for s in item["stages"]), "Unknown feedback stage")
            lessons = read(project / "lessons.json")
            require(item["id"] not in {l["id"] for l in lessons}, "Duplicate lesson id")
            item["recorded_at"] = now()
            item["source_sha256"] = digest(path)
            lessons.append(item)
            atomic(project / "lessons.json", lessons)
            relevant = [indices[s] for s in item["stages"] if any(l["id"] == item["id"] for l in applicable(project, s))]
            if relevant:
                invalidate(state, min(relevant), "New applicable feedback: " + item["id"])
            event(state, "feedback-recorded", id=item["id"], scope=item["scope"])
            save(project, state)
            return {"recorded": item["id"], "scope": item["scope"], "next": current(state)["id"] if current(state) else "COMPLETE", "global_skill_rules_changed": False}
    raise GateError("Unknown command")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("init", "status", "next", "accept", "reopen", "block", "add-reference", "probe", "feedback",
                    "doctor", "dispatch", "preflight", "review-packet", "record-review", "upgrade-harness"):
        child = sub.add_parser(command)
        child.add_argument("--project", type=Path, required=True)
        if command == "init":
            child.add_argument("--name", required=True)
            child.add_argument("--style-id", required=True)
            child.add_argument("--reference", action="append", default=[])
            child.add_argument("--layouts", nargs="+", choices=["landscape", "portrait"], default=["landscape", "portrait"])
            child.add_argument("--no-presenter", action="store_true")
        if command == "accept":
            child.add_argument("--report", required=True)
        if command in {"preflight", "review-packet"}:
            child.add_argument("--report", required=True)
        if command == "dispatch":
            child.add_argument("--focus")
        if command == "record-review":
            child.add_argument("--packet", required=True)
            child.add_argument("--assessment", required=True)
        if command == "reopen":
            child.add_argument("--stage", required=True)
            child.add_argument("--reason", required=True)
        if command == "block":
            child.add_argument("--reason", required=True)
        if command == "add-reference":
            child.add_argument("--path", required=True)
        if command == "feedback":
            child.add_argument("--file", required=True)
    return p


def main():
    try:
        args = parser().parse_args()
        if args.command == "init":
            require(len(args.layouts) == len(set(args.layouts)), "Duplicate layout")
            require(args.style_id and all(c.islower() or c.isdigit() or c == "-" for c in args.style_id), "Use lowercase template id")
        result = run(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result.get("ready_for_review") is False else 0
    except (GateError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(json.dumps({"error": str(exc), "accepted": False}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
