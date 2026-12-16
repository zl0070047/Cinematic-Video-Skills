"""Evidence checks for production. No image scoring or automatic reviewer votes."""
import argparse
import hashlib
import json
from pathlib import Path

STAGES = ("still", "motion", "final")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    require(path.is_file() and path.stat().st_size, f"证据缺失或为空 {path}")
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def text(value):
    return isinstance(value, str) and bool(value.strip())


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(root, stage, candidate=None):
    root = root.resolve()
    require(stage in STAGES, "未知验收阶段")
    project = load(root / "project.json")
    require(project.get("purpose") == "production", "预演或未声明用途，不能正式放行")
    goal = project.get("quality_goal")
    require(text(goal), "缺少用户原始目标 quality_goal")
    q = load(root / "quality.json")
    require(q["project_sha256"] == digest(root / "project.json"), "项目已变，更换证据重新审查")
    require(q["goal"] == goal and text(q["reference"]), "目标降级或缺少对照基准")
    require(text(q["route"]) and text(q["version"]), "缺少方案或版本")
    require(q["open_issues"] == [] and q["owner_met_goal"] is True, "核心目标未达或问题未闭环")
    require(isinstance(q["history"], list), "返工历史须为数组")
    for issue in q["history"]:
        require(text(issue["problem"]) and text(issue["route"]), "缺少历史问题或原方案")
        require(type(issue["attempts"]) is int and issue["attempts"] >= 1, "无效次数")
        require(type(issue["user_rejected"]) is bool and type(issue["wrong_direction"]) is bool,
                "须明确用户否决和方向判断")
        require(text(issue["retest"]), "缺少同口径复测记录")
        if issue["user_rejected"]:
            require(text(issue["recalibration"]), "用户否决，先重校验收口径")
        if issue["wrong_direction"] or issue["attempts"] >= 2:
            require(issue["route"].strip().casefold() != q["route"].strip().casefold()
                    and text(issue["comparison"]), "停用失败路线，重做或替换并附对照证据")
    hashes = set()
    for name in STAGES[:STAGES.index(stage) + 1]:
        item = q[name]
        target = (root / item["file"]).resolve()
        require(root in target.parents, "证据应在项目内")
        sha = digest(target)
        require(sha not in hashes, "不同阶段不可共用同一份样本")
        hashes.add(sha)
        if name == "final":
            require(candidate and target == candidate.resolve(), "交付文件与送审对象不一致")
            require(item["technical"] == "PASS" and text(item["technical_record"]), "技术检查缺失")
        votes = item["reviews"]
        require(isinstance(votes, list) and len(votes) == 2, name + " 缺双评")
        ids = set()
        for v in votes:
            require(text(v["reviewer"]) and text(v["evidence"]), name + " 缺审片人或依据")
            ids.add(v["reviewer"].strip().casefold())
            require(v["sha256"] == sha and v["version"] == q["version"], name + " 复用了旧证据")
            require(v["goal"] == goal and v["verdict"] == "PASS" and v["blockers"] == [],
                    name + " 目标未通过，任何一方退回或待证均暂停")
            require(v["native_view"] is True, name + " 缺原尺寸检查")
            if name != "still":
                require(v["full_speed"] is True, name + " 缺原速完整播放")
        require(len(ids) == 2, name + " 必须独立双评")
        require(votes[0]["evidence"].strip() != votes[1]["evidence"].strip(), name + " 两份评审依据重复")
    return sha


def before_batch(root):
    project = load(root / "project.json")
    if project.get("purpose") == "preview":
        require(not (root / "quality.json").exists() and "quality_goal" not in project,
                "不得把有正式验收记录的项目改为预演")
        return "PREVIEW_ONLY"
    verify(root, "motion")
    return "BATCH_ONLY"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("still", "batch", "release"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--file", type=Path, help="待交付文件，相对项目目录")
    args = parser.parse_args()
    if args.stage == 'release':
        parser.exit(1, 'HOLD legacy reviews cannot authorize release. See v2/references/acceptance.md and rerun the role reviews.\n')
    root = args.root.resolve()
    try:
        stage = dict(still="still", batch="motion", release="final")[args.stage]
        sha = verify(root, stage, root / args.file if args.file else None)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f"HOLD {args.stage} — {exc}\n")
    print({"still": "PILOT_ONLY", "batch": "BATCH_ONLY", "release": "RELEASE"}[args.stage], sha)
