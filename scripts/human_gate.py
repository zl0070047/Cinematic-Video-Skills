"""Offline evidence checks. Only reviewers can judge likeness and anatomy."""
import argparse
import hashlib
import json
import re
from pathlib import Path

STAGES = {
    "brief": "identity.md reference.png profile.png",
    "base": "source.md base.blend wire.png topology.png",
    "clay": ("head.blend report.json 00_front.png 01_left55.png 02_right55.png "
             "03_top35.png frontal.png threequarter.png profile.png eyes.png mouth.png"),
    "eyes": "face.blend gaze.png shut.png profile.png motion.mp4",
    "skin": "skin.blend neutral.png side.png rim.png macro.png",
    "groom": "groom.blend roots.png front.png profile.png motion.mp4",
    "body": "body.blend body.png hand.png grip.png cloth.png",
    "rig": "rig.blend neutral.png extreme.png motion.mp4 checks.json",
    "shot": "final.blend comparison.png target.png motion.mp4 checks.json",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def stages(person):
    return [s for s in STAGES if s != "body" or person["model"]["scope"] == "full"]


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def fingerprint(path):
    require(path.is_file() and path.stat().st_size, f"缺少证据 {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        head = f.read(16)
        if path.suffix == ".png":
            require(head.startswith(b"\x89PNG\r\n\x1a\n"), f"PNG 格式错误 {path}")
        if path.suffix == ".mp4":
            require(head[4:8] == b"ftyp", f"MP4 格式错误 {path}")
        h.update(head)
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def verify(root, person, until=None, packet=False):
    key = person["model"]["id"]
    folder = root / "humans" / key
    order = stages(person)
    until = until or order[-1]
    require(until in order, f"{key} 阶段不适用 {until}")
    chain = digest([person, [fingerprint(root / ref) for ref in person['model']['refs']]])
    for stage in order:
        p = folder / stage
        files = {n: fingerprint(p / n) for n in STAGES[stage].split()}
        views = [v for k, v in files.items() if k.endswith(".png")]
        require(len(set(views)) == len(views), f"{p} 不能用相同图片代替不同视角")
        if stage == "clay":
            audit = load(p / "report.json")
            require(audit["status"] == "PASS" and audit["violations"] == [] and
                    Path(audit["blend_file"]).resolve() == (p / "head.blend").resolve() and
                    {Path(x).resolve() for x in audit["clay_renders"]} ==
                    {(p / n).resolve() for n in files if n[0].isdigit()}, f"{p} 白模审计不匹配")
        if stage in ("rig", "shot"):
            checks = load(p / "checks.json")
            require(checks["status"] == "PASS" and all(checks.get(k) for k in
                    ("coverage", "frames", "results")), f"{p} 技术未通过或缺少检查范围、帧号及结果")
        if stage == "shot" and (root / "project.json").exists():
            for sid in person["shots"]:
                require(re.fullmatch(r"S[A-Za-z0-9_-]+", sid), "非法镜号")
                files[sid + ".mov"] = fingerprint(root / "media" / (sid + ".mov"))
        chain = digest([chain, stage, files])
        if packet and stage == until:
            return chain
        ids, notes = set(), set()
        for slot in ("A", "B"):
            path = p / (slot + ".json")
            require(path.is_file(), f"{path} 待独立审阅")
            r = load(path)
            require(r["packet"] == chain, f"{path} 版本已变，重新看图")
            require(r["verdict"] == "PASS" and r["blockers"] == [], f"{path} 退回或待证")
            for field, seen in (("reviewer", ids), ("observation", notes)):
                value = r[field]
                require(isinstance(value, str) and value.strip() and value.strip().casefold() not in seen,
                        f"{path} 缺少独立 {field}")
                seen.add(value.strip().casefold())
        chain = digest([chain, fingerprint(p / "A.json"), fingerprint(p / "B.json")])
        if stage == until:
            return f"{key} 已核对至 {stage} 的双评记录，未自动判断写实程度"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["init", "packet", "check"])
    parser.add_argument("project", type=Path)
    parser.add_argument("id")
    parser.add_argument("stage", nargs="?", choices=list(STAGES))
    args = parser.parse_args()
    root = args.project.resolve()
    require(re.fullmatch("[a-zA-Z0-9_-]+", args.id), "非法角色 ID")
    from run import asset_plans
    if (root / "project.json").exists():
        shots = load(root / "project.json")["shots"]
    else:
        shots = [dict(id="single", organic=[load(root / "human.json")])]
    people = asset_plans(shots)[1]["tasks"]
    person = next((x for x in people if x["model"]["id"] == args.id), None)
    require(person, "未声明该写实角色")
    if args.mode == "init":
        for stage in stages(person):
            p = root / "humans" / args.id / stage
            p.mkdir(parents=True, exist_ok=True)
            print(stage, STAGES[stage], "A.json B.json")
    else:
        require(args.mode != "packet" or args.stage, "请指定需要评审的阶段")
        print(verify(root, person, args.stage, args.mode == "packet"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f"BLOCKED {error}")
