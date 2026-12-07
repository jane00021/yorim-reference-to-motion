"""Synthetic engine tests only; fixture reviews are not real film approvals."""
import base64
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

import pipeline as p
import harness as h


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.TemporaryDirectory(prefix="motion engine media ")
        cls.media = Path(cls.shared.name)
        for index, color in enumerate(("red", "blue", "green")):
            for layout, size in ((None, "64x64"), ("landscape", "96x54"), ("portrait", "54x96")):
                suffix = "-" + layout if layout else ""
                result = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}:r=10:d=1",
                                         "-f", "lavfi", "-i", f"sine=frequency={440 + index * 100}:duration=1", "-shortest",
                                         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.media / f"{color}{suffix}.mp4")],
                                        capture_output=True, timeout=30)
                if result.returncode:
                    raise RuntimeError(result.stderr.decode("utf-8", "replace"))

    @classmethod
    def tearDownClass(cls):
        cls.shared.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="motion engine test ")
        self.project = Path(self.temp.name) / "project with spaces"
        self.invoke("init", "--name", "合成门禁测试", "--style-id", "fixture-style", "--reference", str(self.media / "red.mp4"))

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, command, *args):
        return p.run(p.parser().parse_args([command, "--project", str(self.project), *args]))

    def file(self, name, value="Synthetic fixture, not production approval"):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, (dict, list)):
            p.atomic(path, value)
        elif isinstance(value, bytes):
            path.write_bytes(value)
        else:
            path.write_text(value, encoding="utf-8")
        return name

    def media_copy(self, name, color="blue", layout=None):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        suffix = "-" + layout if layout else ""
        shutil.copyfile(self.media / f"{color}{suffix}.mp4", path)
        return name

    def report(self):
        request = self.invoke("next")
        path = Path(request["report_to_complete"])
        report = p.read(path)
        stage = report["stage"]
        folder = "artifacts/" + stage + "/"
        report["unresolved"] = []
        report["applied_lessons"] = [l["id"] for l in request["required_lessons"]]
        for artifact in report["artifacts"]:
            artifact["path"] = (self.media_copy(folder + artifact["role"] + ".mp4") if artifact["role"] in h.VIDEO_ROLES | {"audio-mix"}
                                else self.file(folder + artifact["role"] + ".txt"))
        def set_role(role, name):
            next(a for a in report["artifacts"] if a["role"] == role)["path"] = name
        if stage == "00-intake":
            set_role("source-video", str(self.media / "red.mp4"))
            set_role("source-probe", self.invoke("probe")["source_probe"])
        if stage == "01-observe":
            clip = self.media_copy(folder + "G01.mp4", "red")
            frames = []
            png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/a9sAAAAASUVORK5CYII=")
            for index, time in enumerate((0.1, 0.5, 0.9)):
                frames.append({"time": time, "path": self.file(folder + f"frame{index}.png", png)})
            group = {"id": "G01", "family": "fixture", "purpose": "Fixture purpose", "relation": "comparison", "carrier": "fixture card",
                     "context_before": "fixture opening", "context_after": "fixture return", "sound": "synthetic sine",
                     "sources": [{"video": str(self.media / "red.mp4"), "start": 0.0, "end": 1.0, "clip": clip, "frames": frames}],
                     "action_phases": [{"phase": phase, "observed": "Synthetic process fixture"} for phase in ("enter", "progress", "hold", "exit")]}
            set_role("group-catalog", self.file(folder + "catalog.json", {"groups": [group]}))
            set_role("reference-clip", clip)
            set_role("process-frame", frames[1]["path"])
        if stage == "02-pilot":
            report["comparisons"] = [{"target": "G01", "reference": "artifacts/01-observe/G01.mp4",
                "output": next(a["path"] for a in report["artifacts"] if a["role"] == "comparison-video"),
                "preserved_mechanisms": ["Synthetic fixture, not a real reconstruction"], "intentional_adaptations": []}]
        if stage == "03-library":
            source = folder + "src/"
            self.file(source + "entry.py", "def render(t, params): return params\n")
            contract = self.file(source + "contract.json", {"inputs": ["title"], "invariants": ["fixture"], "action_phases": ["enter", "progress", "hold", "exit"],
                                                           "layouts": ["landscape", "portrait"], "entry": "entry.py"})
            tests = []
            for layout in ("landscape", "portrait"):
                for kind in ("replay", "changed-content"):
                    video = self.media_copy(folder + layout + kind + ".mp4", layout=layout)
                    review = self.file(folder + layout + kind + ".json", {"passed": True, "findings": "Synthetic engine fixture only", "video_sha256": p.digest(self.project / video)})
                    tests.append({"layout": layout, "kind": kind, "video": video, "review": review})
            set_role("runtime-source", source.rstrip("/"))
            set_role("library-catalog", self.file(folder + "catalog.json", {"groups": [{"id": "G01", "status": "parameterized", "contract": contract, "tests": tests}]}))
        if stage in {"04-trial", "07-cleanroom"}:
            video = self.media_copy(folder + "new-input.mp4", "blue" if stage == "04-trial" else "green")
            data = {"voice": video, "voice_sha256": p.digest(self.project / video), "presenter_video": video, "presenter_kind": "real-input"}
            set_role("trial-input" if stage == "04-trial" else "cleanroom-input", self.file(folder + "input.json", data))
            if stage == "04-trial":
                set_role("word-evidence", self.file(folder + "words.json", {"voice_sha256": data["voice_sha256"], "method": "asr-corrected", "clock": "voice-file-seconds", "words": [{"text": "fixture", "start": 0.1, "end": 0.8}]}))
            else:
                self.package_path = self.project / "artifacts/06-package/template.motion"
                extracted = self.project / folder / "extracted"
                with zipfile.ZipFile(self.package_path) as archive:
                    archive.extractall(extracted)
                set_role("cleanroom-source", folder + "extracted")
                set_role("cleanroom-review", self.file(folder + "cleanroom.json", {"package_sha256": p.digest(self.package_path), "only_package_entry": True, "hidden_author_dependencies": [],
                    "tested_cases": ["defaults", "changed-content", "long-text", "item-count", "relocated-path"]}))
        if stage in {"05-encoded", "07-cleanroom"}:
            rows = []
            for layout in ("landscape", "portrait"):
                video = self.media_copy(folder + layout + ".mp4", "green", layout=layout)
                review = self.file(folder + layout + "-review.json", {"video_sha256": p.digest(self.project / video), "continuous_viewing": True, "listening": True,
                                                                       "findings": "Synthetic method declarations used only to test the gate engine"})
                rows.append({"layout": layout, "video": video, "sha256": p.digest(self.project / video), "review": review})
            set_role("layout-matrix", self.file(folder + "layouts.json", {"layouts": rows}))
            video_role = "final-video" if stage == "05-encoded" else "cleanroom-video"
            set_role(video_role, rows[0]["video"])
            report["artifacts"].append({"role": video_role, "path": rows[1]["video"]})
        if stage == "06-package":
            manifest = {"format": "motiongit-template", "template": {"id": "fixture-style", "version": "1.0.0"}, "runtime": {"entry": "entry.py", "dependencyLock": "lock.json"},
                        "parameters": {"schema": "schema.json"}, "assets": {"manifest": "assets.json"}, "ai": {"entry": "SKILL.md", "guide": "guide.json"},
                        "license": {"file": "LICENSE.txt"}, "integrity": "integrity.json"}
            path = self.project / folder / "template.motion"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("motion.json", json.dumps(manifest))
                for member in ("entry.py", "lock.json", "schema.json", "assets.json", "SKILL.md", "guide.json", "LICENSE.txt", "integrity.json"):
                    archive.writestr(member, (self.project / "artifacts/03-library/src/entry.py").read_bytes() if member == "entry.py" else b"fixture only")
            source = self.project / folder / "portable"
            with zipfile.ZipFile(path) as archive:
                archive.extractall(source)
            set_role("portable-source", folder + "portable")
            set_role("motion-package", folder + "template.motion")
            packaging = {"package_sha256": p.digest(path)}
            for command in ("scan", "pack", "inspect"):
                log = self.file(folder + command + ".log", "Synthetic unit-test stub, not a real MotionGit command")
                packaging[command] = {"command": "fixture " + command, "exit_code": 0, "tool_sha256": "unit-test-stub", "log": log}
            set_role("packaging-report", self.file(folder + "packaging.json", packaging))
        if stage == "08-release":
            package = self.project / "artifacts/06-package/template.motion"
            target = self.project / folder / "release.motion"
            shutil.copyfile(package, target)
            set_role("release-package", folder + "release.motion")
            set_role("release-receipt", self.file(folder + "release.json", {"template_id": "fixture-style", "version": "1.0.0", "package_sha256": p.digest(package),
                "layouts": ["landscape", "portrait"], "presenter_verified": True, "verification_scope": "Synthetic engine fixture; no real production validation", "limitations": ["Unit test only"]}))
        for check, definition in zip(report["checks"], request["stage"]["checks"]):
            check.update(passed=True, method=definition["methods"][0], finding="Synthetic engine fixture; no real viewing or listening claim", evidence=[a["path"] for a in report["artifacts"]])
        p.atomic(path := Path(request["report_to_complete"]), report)
        return path, report

    def accept_next(self):
        path, _ = self.report()
        self.complete_review(path)
        return self.invoke("accept", "--report", str(path))

    def complete_review(self, path, decision="pass", advisory=False):
        if p.read(path)["stage"] not in p.read(self.project / ".pipeline/harness.json")["review_stages"]:
            return None
        request = self.invoke("review-packet", "--report", str(path))
        packet = p.read(request["packet"])
        assessment = p.read(request["assessment"])
        assessment["observer"].update(client="synthetic-test-fixture", model="no-model-executed", session="unit-test")
        for check, criterion in zip(assessment["checks"], packet["criteria"]):
            check.update(decision=decision, method=criterion["methods"][0], observed="Synthetic test observation; no production viewing or listening performed", evidence_ids=[v["id"] for v in packet["videos"]],
                         intentional_adaptations=["Fixture adaptation used to verify creative freedom"])
            if advisory:
                check["issues"] = [{"severity":"advisory", "finding":"Optional aesthetic improvement should not block a working result"}]
        p.atomic(Path(request["assessment"]), assessment)
        self.invoke("record-review", "--packet", request["packet"], "--assessment", request["assessment"])
        return request

    def through(self, count):
        for _ in range(count):
            self.accept_next()

    def test_full_sequence_and_resume(self):
        self.through(9)
        self.assertIsNone(self.invoke("status")["current"])
        self.assertIn("COMPLETE", (self.project / "HANDOFF.md").read_text(encoding="utf-8"))

    def test_no_skipping(self):
        path, report = self.report()
        report["stage"] = "06-package"
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "No skipping"):
            self.invoke("accept", "--report", str(path))

    def test_draft_and_missing_checks_rejected(self):
        request = self.invoke("next")
        with self.assertRaises(p.GateError):
            self.invoke("accept", "--report", request["report_to_complete"])
        path, report = self.report()
        report["checks"].pop()
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "Missing check"):
            self.invoke("accept", "--report", str(path))

    def test_old_report_invalidates_from_earliest(self):
        path, report = self.report()
        self.invoke("accept", "--report", str(path))
        self.through(2)
        report["notes"] = "Later edit invalidates its acceptance"
        p.atomic(path, report)
        status = self.invoke("status")
        self.assertEqual(status["current"]["id"], "00-intake")
        self.assertTrue(all(s["status"] == "pending" for s in status["stages"]))
        self.assertTrue(status["stages"][0]["prior_receipts"])

    def test_directory_new_file_invalidates_library_only(self):
        self.through(4)
        self.file("artifacts/03-library/src/new-code.py", "new code")
        status = self.invoke("status")
        self.assertEqual(status["current"]["id"], "03-library")
        self.assertTrue(all(s["status"] == "passed" for s in status["stages"][:3]))

    def test_linked_frame_change_invalidates_observation(self):
        self.through(2)
        self.file("artifacts/01-observe/frame0.png", b"changed bytes")
        self.assertEqual(self.invoke("status")["current"]["id"], "01-observe")

    def test_missing_file_rejected(self):
        path, report = self.report()
        (self.project / report["artifacts"][-1]["path"]).unlink()
        with self.assertRaisesRegex(p.GateError, "Missing evidence"):
            self.invoke("accept", "--report", str(path))

    def test_unresolved_or_string_pass_rejected(self):
        path, report = self.report()
        report["unresolved"] = ["Not fixed"]
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "Unresolved"):
            self.invoke("accept", "--report", str(path))
        report["unresolved"] = []
        report["checks"][0]["passed"] = "true"
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "has not passed"):
            self.invoke("accept", "--report", str(path))

    def test_feedback_reopens_only_affected_stage_and_stays_local(self):
        self.through(4)
        path = self.file("feedback/P001.json", {"id": "P001", "scope": "group", "target": "G01", "stages": ["03-library"],
            "symptom": "Synthetic feedback", "rule": "Preserve tested mechanism", "source": "Synthetic fixture"})
        result = self.invoke("feedback", "--file", path)
        self.assertEqual(result["next"], "03-library")
        self.assertFalse(result["global_skill_rules_changed"])
        self.assertNotIn("P001", {l["id"] for l in p.read(p.SKILL / "lessons.json")})

    def test_other_style_lesson_does_not_apply(self):
        lessons = p.applicable(self.project, "05-encoded")
        self.assertNotIn("QL01", {l["id"] for l in lessons})
        self.assertNotIn("XL01", {l["id"] for l in lessons})

    def test_mutated_receipt_is_detected(self):
        self.through(1)
        state = p.read(self.project / ".pipeline/state.json")
        receipt = self.project / state["stages"][0]["receipt"]
        data = p.read(receipt)
        data["tracked"] = []
        p.atomic(receipt, data)
        self.assertEqual(self.invoke("status")["current"]["id"], "00-intake")

    def test_missing_layout_not_silently_reduced(self):
        self.through(5)
        path, report = self.report()
        matrix = self.project / next(a["path"] for a in report["artifacts"] if a["role"] == "layout-matrix")
        data = p.read(matrix)
        data["layouts"].pop()
        p.atomic(matrix, data)
        with self.assertRaisesRegex(p.GateError, "coverage mismatch"):
            self.invoke("accept", "--report", str(path))

    def test_interpolated_word_times_rejected(self):
        self.through(4)
        path, report = self.report()
        words = self.project / next(a["path"] for a in report["artifacts"] if a["role"] == "word-evidence")
        data = p.read(words)
        data["method"] = "equal-character-interpolation"
        p.atomic(words, data)
        with self.assertRaisesRegex(p.GateError, "word timing"):
            self.invoke("accept", "--report", str(path))

    def test_wrong_final_package_rejected(self):
        self.through(8)
        path, report = self.report()
        package = self.project / next(a["path"] for a in report["artifacts"] if a["role"] == "release-package")
        with package.open("ab") as stream:
            stream.write(b"changed-release")
        with self.assertRaisesRegex(p.GateError, "differs"):
            self.invoke("accept", "--report", str(path))

    def test_second_input_cannot_reuse_trial(self):
        self.through(7)
        path, report = self.report()
        data_path = self.project / next(a["path"] for a in report["artifacts"] if a["role"] == "cleanroom-input")
        old = p.read(self.project / "artifacts/04-trial/input.json")
        p.atomic(data_path, old)
        with self.assertRaisesRegex(p.GateError, "second independent"):
            self.invoke("accept", "--report", str(path))

    def test_archive_traversal_rejected(self):
        path = self.project / "bad.motion"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("../outside.txt", "bad")
        with self.assertRaisesRegex(p.GateError, "escapes"):
            p.check_package(path)

    def test_cleanroom_source_must_match_package(self):
        self.through(7)
        path, report = self.report()
        self.file("artifacts/07-cleanroom/extracted/entry.py", "Different renderer")
        with self.assertRaisesRegex(p.GateError, "differs from archive"):
            self.invoke("accept", "--report", str(path))

    def test_packed_library_entry_must_be_in_archive(self):
        self.through(6)
        path, report = self.report()
        package = self.project / "artifacts/06-package/template.motion"
        with zipfile.ZipFile(package) as archive:
            content = {name: archive.read(name) for name in archive.namelist()}
        content["entry.py"] = b"different source"
        with zipfile.ZipFile(package, "w") as archive:
            for name, data in content.items():
                archive.writestr(name, data)
        self.file("artifacts/06-package/portable/entry.py", "different source")
        with self.assertRaisesRegex(p.GateError, "Runtime group source omitted"):
            self.invoke("accept", "--report", str(path))

    def test_lock_does_not_allow_second_writer(self):
        with p.locked(self.project):
            with self.assertRaisesRegex(p.GateError, "Another writer"):
                self.invoke("status")
        self.assertFalse((self.project / ".pipeline/writer.lock").exists())

    def test_initialize_never_overwrites_existing_work(self):
        with self.assertRaisesRegex(p.GateError, "empty/new"):
            self.invoke("init", "--name", "overwrite", "--style-id", "fixture-style")

    def test_reopen_and_block_keep_single_current_stage(self):
        self.through(3)
        self.invoke("reopen", "--stage", "02-pilot", "--reason", "Synthetic revision")
        self.invoke("block", "--reason", "Need actual new presenter recording")
        status = self.invoke("status")
        self.assertEqual(status["current"]["id"], "02-pilot")
        self.assertIn("presenter", status["blocker"])

    def test_author_self_check_cannot_release_perceptual_stage(self):
        self.through(2)
        path, _ = self.report()
        self.assertTrue(self.invoke("preflight", "--report", str(path))["ready_for_review"])
        with self.assertRaisesRegex(p.GateError, "author self-check"):
            self.invoke("accept", "--report", str(path))

    def test_text_file_cannot_impersonate_encoded_video(self):
        self.through(2)
        path, report = self.report()
        fake = self.file("artifacts/02-pilot/fake.mp4", "This is not a media file")
        next(a for a in report["artifacts"] if a["role"] == "comparison-video")["path"] = fake
        report["comparisons"][0]["output"] = fake
        for check in report["checks"]:
            check["evidence"] = [a["path"] for a in report["artifacts"]]
        p.atomic(path, report)
        result = self.invoke("preflight", "--report", str(path))
        self.assertFalse(result["ready_for_review"])
        self.assertIn("ffprobe failed", result["hard_findings"][0]["message"])

    def test_actual_aspect_ratio_must_match_claim(self):
        self.through(5)
        path, report = self.report()
        matrix = self.project / next(a["path"] for a in report["artifacts"] if a["role"] == "layout-matrix")
        data = p.read(matrix)
        row = data["layouts"][1]
        self.media_copy(row["video"], "green", layout="landscape")
        row["sha256"] = p.digest(self.project / row["video"])
        review_path = self.project / row["review"]
        review = p.read(review_path)
        review["video_sha256"] = row["sha256"]
        p.atomic(review_path, review)
        p.atomic(matrix, data)
        result = self.invoke("preflight", "--report", str(path))
        self.assertFalse(result["ready_for_review"])
        self.assertIn("dimensions", result["hard_findings"][0]["message"])

    def test_review_cannot_survive_source_change(self):
        self.through(2)
        path, report = self.report()
        self.complete_review(path)
        editable = next(a["path"] for a in report["artifacts"] if a["role"] == "editable-source")
        self.file(editable, "Changed source after review")
        with self.assertRaisesRegex(p.GateError, "needs review-packet"):
            self.invoke("accept", "--report", str(path))

    def test_review_cannot_survive_report_change(self):
        self.through(2)
        path, report = self.report()
        request = self.complete_review(path)
        report["notes"] = "Changed after evidence review"
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "Review is stale"):
            self.invoke("record-review", "--packet", request["packet"], "--assessment", request["assessment"])

    def test_intentional_adaptation_and_advisory_do_not_block(self):
        self.through(2)
        path, _ = self.report()
        self.complete_review(path, advisory=True)
        result = self.invoke("accept", "--report", str(path))
        self.assertEqual(result["accepted"], "02-pilot")

    def test_revise_review_does_not_pass(self):
        self.through(2)
        path, _ = self.report()
        self.complete_review(path, decision="revise")
        with self.assertRaisesRegex(p.GateError, "needs review-packet"):
            self.invoke("accept", "--report", str(path))

    def test_review_frames_have_actual_pts_and_detect_changes(self):
        self.through(2)
        path, _ = self.report()
        request = self.complete_review(path)
        packet = p.read(request["packet"])
        self.assertTrue(all(frame["decoded_pts"] is not None for frame in packet["frames"]))
        self.assertGreaterEqual(packet["frames"][0]["decoded_pts"], packet["frames"][0]["requested_offset"] - 0.0001)
        self.file(packet["frames"][0]["path"], b"Changed frame")
        with self.assertRaisesRegex(p.GateError, "Review frame changed"):
            self.invoke("accept", "--report", str(path))

    def test_nonexistent_evidence_id_rejected(self):
        self.through(2)
        path, _ = self.report()
        request = self.complete_review(path)
        assessment_path = Path(request["assessment"])
        data = p.read(assessment_path)
        data["checks"][0]["evidence_ids"] = ["old-or-imaginary-frame"]
        p.atomic(assessment_path, data)
        with self.assertRaisesRegex(p.GateError, "nonexistent or old"):
            self.invoke("record-review", "--packet", request["packet"], "--assessment", str(assessment_path))

    def test_still_frame_cannot_prove_continuous_playback(self):
        self.through(2)
        path, _ = self.report()
        request = self.complete_review(path)
        packet = p.read(request["packet"])
        assessment_path = Path(request["assessment"])
        data = p.read(assessment_path)
        item = next(c for c in data["checks"] if c["id"] == "full-motion")
        item["method"] = "encoded-playback"
        item["evidence_ids"] = [packet["frames"][0]["id"]]
        p.atomic(assessment_path, data)
        with self.assertRaisesRegex(p.GateError, "not only a still frame"):
            self.invoke("record-review", "--packet", request["packet"], "--assessment", str(assessment_path))

    def test_task_plan_can_be_merged_or_reordered(self):
        result = self.invoke("dispatch", "--focus", "自行选组与新的实现方案")
        work = p.read(result["work_order"])
        self.assertTrue(work["plan_is_advisory"])
        self.assertTrue(work["creative_freedom"])
        p.atomic(Path(result["editable_plan"]), {"steps": [{"action": "Merged alternative approach"}], "editable": True})
        self.assertEqual(self.invoke("status")["current"]["id"], "00-intake")

    def test_repeat_failure_is_advisory_not_creative_attempt_limit(self):
        request = self.invoke("next")
        results = [self.invoke("preflight", "--report", request["report_to_complete"]) for _ in range(3)]
        self.assertEqual(results[-1]["same_failure_count"], 3)
        self.assertTrue(results[-1]["advisory"])
        self.assertIsNone(self.invoke("status")["blocker"])

    def test_doctor_does_not_claim_model_observation(self):
        result = self.invoke("doctor")
        self.assertTrue(result["tools"]["ffmpeg"]["available"])
        self.assertEqual(result["observation_capabilities"]["listening"], "not-tested")
        self.assertEqual(result["observation_capabilities"]["vision"], "not-tested")

    def test_harness_policy_change_invalidates_prior_gate(self):
        self.through(1)
        path = self.project / ".pipeline/harness.json"
        data = p.read(path)
        data["version"] = "changed-policy"
        p.atomic(path, data)
        self.assertEqual(self.invoke("status")["current"]["id"], "00-intake")

    def test_legacy_project_can_upgrade_without_fabricating_progress(self):
        (self.project / ".pipeline/harness.json").unlink()
        result = self.invoke("upgrade-harness")
        self.assertEqual(result["status"], "upgraded")
        status = self.invoke("status")
        self.assertEqual(status["harness_version"], "1.1.0")
        self.assertFalse(any(s["status"] == "passed" for s in status["stages"]))

    def test_review_sampling_is_extendable(self):
        self.through(2)
        path, report = self.report()
        video = next(a for a in report["artifacts"] if a["role"] == "comparison-video")
        video["review_points"] = [{"time": time, "purpose": "Agent-chosen detailed observation"} for time in (0.1, 0.3, 0.5, 0.9)]
        p.atomic(path, report)
        result = self.invoke("review-packet", "--report", str(path))
        packet = p.read(result["packet"])
        self.assertEqual(sum(f["media_sha256"] == p.digest(self.project / video["path"]) for f in packet["frames"]), 4)

    def test_comparison_uses_registered_reference(self):
        self.through(2)
        path, report = self.report()
        report["comparisons"][0]["reference"] = self.media_copy("artifacts/02-pilot/unregistered.mp4", "red")
        p.atomic(path, report)
        with self.assertRaisesRegex(p.GateError, "observed catalog"):
            self.invoke("accept", "--report", str(path))

    def test_review_must_cover_reference_and_current_output(self):
        self.through(2)
        path, _ = self.report()
        request = self.complete_review(path)
        packet = p.read(request["packet"])
        assessment_path = Path(request["assessment"])
        assessment = p.read(assessment_path)
        for check in assessment["checks"]:
            check["evidence_ids"] = [packet["videos"][0]["id"]]
        p.atomic(assessment_path, assessment)
        with self.assertRaisesRegex(p.GateError, "both source and output"):
            self.invoke("record-review", "--packet", request["packet"], "--assessment", str(assessment_path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
