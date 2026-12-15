"""Positive controls use synthetic records only, never production approvals."""
import json
import tempfile
import unittest
from pathlib import Path
from quality_gate import verify, before_batch, digest


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.project = self.p / "project.json"
        self.project.write_text('{"purpose":"production","quality_goal":"realism"}')
        self.q = dict(version="r", project_sha256=digest(self.project), goal="realism",
                      owner_met_goal=True, reference="benchmark", route="rebuild",
                      history=[], open_issues=[])
        for stage in ("still", "motion", "final"):
            file = self.p / stage
            file.write_text(stage)
            votes = [dict(reviewer=k, evidence=k+" notes", version="r", goal="realism",
                          sha256=digest(file), verdict="PASS", blockers=[], native_view=True,
                          full_speed=True) for k in ("a", "b")]
            self.q[stage] = dict(file=stage, reviews=votes)
        self.q["final"].update(technical="PASS", technical_record="decode log")
        self.save()

    def save(self):
        (self.p / "quality.json").write_text(json.dumps(self.q))

    def release(self):
        self.save()
        return verify(self.p, "final", self.p / "final")

    def test_valid_and_file_swap(self):
        self.assertEqual(before_batch(self.p), "BATCH_ONLY")
        self.assertEqual(self.release(), digest(self.p / "final"))
        with self.assertRaises(ValueError):
            verify(self.p, "final", self.p / "motion")
        (self.p / "final").write_text("new edit")
        with self.assertRaises(ValueError):
            self.release()

    def test_r09_model_look_despite_pass(self):
        self.q["still"]["reviews"][0]["blockers"] = ["黑窗与方盒车体"]
        self.save()
        with self.assertRaises(ValueError):
            before_batch(self.p)

    def test_r10_technical_pass_owner_veto(self):
        self.q["owner_met_goal"] = False
        with self.assertRaises(ValueError):
            self.release()

    def test_user_rejected_requires_recalibration(self):
        self.q["history"] = [dict(problem="toy look", route="first", attempts=1,
                                  user_rejected=True, wrong_direction=False, retest="new")]
        with self.assertRaises(KeyError):
            self.release()
        self.q["history"][0]["recalibration"] = "old sample now fails"
        self.release()

    def test_retire_strategy(self):
        h = dict(problem="toy look", route="rebuild", attempts=2, user_rejected=False,
                 wrong_direction=False, retest="new", comparison="A/B")
        self.q["history"] = [h]
        with self.assertRaises(ValueError):
            self.release()
        h.update(wrong_direction=True, attempts=1)
        with self.assertRaises(ValueError):
            self.release()
        self.q["route"] = "replace"
        self.release()

    def test_one_reviewer_missing_or_repeat(self):
        votes = self.q["motion"]["reviews"]
        votes[1]["reviewer"] = " A "
        with self.assertRaises(ValueError):
            self.release()
        votes.pop()
        with self.assertRaises(ValueError):
            self.release()

    def test_no_score_override(self):
        for key, value in dict(verdict="PENDING", native_view=False, full_speed=False,
                               goal="no intersections", version="stale").items():
            with self.subTest(field=key):
                v = self.q["final"]["reviews"][1]
                old = v[key]
                v[key] = value
                with self.assertRaises(ValueError):
                    self.release()
                v[key] = old

    def test_preview_and_missing(self):
        (self.p / "quality.json").unlink()
        with self.assertRaises(FileNotFoundError):
            before_batch(self.p)
        self.project.write_text('{"purpose":"preview"}')
        self.assertEqual(before_batch(self.p), "PREVIEW_ONLY")
        with self.assertRaises(ValueError):
            self.release()

    def test_changed_project(self):
        self.project.write_text(self.project.read_text()+" ")
        with self.assertRaises(ValueError):
            self.release()


if __name__ == "__main__":
    unittest.main()
