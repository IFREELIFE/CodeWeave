"""Compare pinned versions with public releases on demand. Never installs updates."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import sys

from releases import BUNDLES, SNAPSHOTS, WEB, check_pins, latest, settings, version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="查询 GitHub 发布、默认分支提交及 npm 版本")
    args = parser.parse_args()
    config = settings()
    check_pins(config)
    names = [*BUNDLES, WEB, *SNAPSHOTS]
    failed = False
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(latest, name) for name in names} if args.online else {}
        for name in names:
            local = config[name]["version"]
            if name not in jobs:
                print(name, local, "离线，未查询上游")
                continue
            try:
                remote = jobs[name].result()
                if name in SNAPSHOTS:
                    print(name, local[:12], remote[:12], "已匹配" if remote == local else "上游提交不同，需审查所选模块")
                    continue
                status = ("可更新" if version(remote) > version(local) else
                          "已匹配" if remote == local else "本地较新，请核对来源")
                print(name, local, remote, status)
            except Exception as exc:
                print(name, local, "查询失败", type(exc).__name__)
                failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
