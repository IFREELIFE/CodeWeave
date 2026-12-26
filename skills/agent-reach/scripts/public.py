"""Read public information with the pinned Agent Reach package, without setup/login."""
import argparse
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[3]
RUNTIME = ROOT / ".runtime"
ACTIONS = {
    "github": ("read", "search"),
    "v2ex": ("read", "hot", "node", "user"),
    "bilibili": ("read", "hot", "search"),
    "youtube": ("read", "search", "subtitle"),
    "web": ("read", "search"),
}


def isolate():
    if Path(sys.prefix).resolve() != (RUNTIME / "reach").resolve() or not sys.flags.isolated:
        sys.exit("Use D:\\MySkills\\.runtime\\reach\\Scripts\\python.exe -I with this script")
    home = RUNTIME / "reach-public"
    home.mkdir(exist_ok=True)
    os.chdir(home)
    # Keep OS essentials only. No host tokens, CLI login, browser profile or personal configs.
    for key in list(os.environ):
        if key.upper() not in {"WINDIR", "SYSTEMROOT", "TEMP", "TMP", "COMSPEC", "PATHEXT", "SYSTEMDRIVE",
                               "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS", "OS"}:
            del os.environ[key]
    os.environ.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "Roaming"),
                      LOCALAPPDATA=str(home / "Local"), XDG_CONFIG_HOME=str(home / "config"),
                      PATH=os.pathsep.join([str(Path(sys.executable).parent),
                                            str(Path(os.environ["SystemRoot"]) / "System32")]),
                      PYTHONUTF8="1", PYTHONNOUSERSITE="1", AGENT_REACH_NO_CLOUD_HINT="1")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("channel", choices=ACTIONS)
    parser.add_argument("action")
    parser.add_argument("value", nargs="?")
    parser.add_argument("--limit", type=int, choices=range(1, 21))
    parser.add_argument("--lang")
    args = parser.parse_args()
    if args.action not in ACTIONS[args.channel]:
        parser.error("Allowed actions: " + ", ".join(ACTIONS[args.channel]))
    if args.action == "hot":
        if args.value is not None:
            parser.error("hot takes no target")
    elif not args.value or not args.value.strip() or args.value.lstrip().startswith("-"):
        parser.error("Supply a public target or search phrase")
    if args.channel == "web" and args.action == "read":
        url = urlsplit(args.value)
        if url.scheme not in ("http", "https") or not url.hostname or url.username is not None or url.query or url.fragment:
            parser.error("Use a public HTTP(S) page without credentials, query strings or fragments")
    isolate()
    from agent_reach.channels import get_channel
    from agent_reach.runtime.dispatch import find_action, run_action
    channel = get_channel(args.channel)
    action = find_action(channel, args.action)
    params = {p.name: args.value for p in action.params if p.required}
    for flag in ("limit", "lang"):
        if getattr(args, flag) is not None:
            if flag not in {p.name for p in action.params}:
                parser.error(f"--{flag} is not supported for this action")
            params[flag] = getattr(args, flag)
    backend = "github-api" if args.channel == "github" else None
    if args.channel == "bilibili" and args.action != "search":
        backend = "bilibili-api"
    result = run_action(channel, args.action, params, timeout=35, only_backend=backend)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
