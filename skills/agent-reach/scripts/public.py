"""Read public information with the pinned Agent Reach package, without setup/login."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit
import yaml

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
        sys.exit(f"Use {RUNTIME / 'reach/Scripts/python.exe'} -I with this script")
    home = Path(tempfile.gettempdir()).resolve() / "MySkills-Reach-public-v2"
    home.mkdir(mode=0o700, exist_ok=True)
    if home.resolve() != home:
        raise OSError("Unexpected state path")
    with tempfile.TemporaryFile(dir=home):
        pass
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


def permissions(path):
    policy = yaml.safe_load(path.read_text(encoding="utf8"))["agent-reach"]
    if (policy["authentication"] != "disabled" or policy["paid_transcription"] is not False
            or not isinstance(policy["channels"], list) or not set(policy["channels"]) <= ACTIONS.keys()
            or any(type(policy[key]) is not int for key in ("default_pages", "max_pages"))
            or not 1 <= policy["default_pages"] <= policy["max_pages"] <= 10):
        raise ValueError("Unsupported Agent Reach policy")
    return policy


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    policy = permissions(ROOT / "config/policies.yaml")
    parser.add_argument("channel", choices=policy["channels"])
    parser.add_argument("action")
    parser.add_argument("value", nargs="?")
    parser.add_argument("--limit", type=int, choices=range(1, 21))
    parser.add_argument("--lang")
    parser.add_argument("--max-pages", type=int, choices=range(1, policy["max_pages"] + 1))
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
    discussion = args.channel in {"github", "v2ex"} and args.action == "read"
    if args.max_pages is not None and not discussion:
        parser.error("--max-pages applies only to GitHub and V2EX read")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        isolate()
    except OSError:
        print(json.dumps({"ok": False, "items": [], "error": {"code": "STATE_UNWRITABLE"}}))
        return 1
    from agent_reach.channels import get_channel
    from agent_reach.runtime import dispatch
    channel = copy.copy(get_channel(args.channel))
    if discussion:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from discussion import reader
        channel._api_read = reader(args.channel, args.max_pages or policy["default_pages"])
    action = dispatch.find_action(channel, args.action)
    params = {p.name: args.value for p in action.params if p.required}
    for flag in ("limit", "lang"):
        if getattr(args, flag) is not None:
            if flag not in {p.name for p in action.params}:
                parser.error(f"--{flag} is not supported for this action")
            params[flag] = getattr(args, flag)
    backend = "github-api" if args.channel == "github" else None
    if args.channel == "bilibili" and args.action != "search":
        backend = "bilibili-api"
    result = request(dispatch, channel, args.action, params, backend)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


def request(dispatch, channel, action, params, backend):
    # One CLI process handles one request. A failed health log must not lose a valid response.
    remember = dispatch._remember
    warnings = []

    def record(*args):
        try:
            remember(*args)
        except OSError:
            warnings.append("STATE_WRITE_FAILED")

    dispatch._remember = record
    try:
        result = dispatch.run_action(channel, action, params, timeout=35, only_backend=backend)
    except OSError:
        return {"ok": False, "items": [], "error": {"code": "LOCAL_IO_FAILED"}}
    finally:
        dispatch._remember = remember
    for item in result["items"]:
        if "coverage" in item:
            result["meta"]["coverage"] = item.pop("coverage")
            if not result["meta"]["coverage"]["complete"]:
                warnings.append("PARTIAL_RESULT")
    if warnings:
        result["meta"]["warnings"] = warnings
    return result


if __name__ == "__main__":
    sys.exit(main())
