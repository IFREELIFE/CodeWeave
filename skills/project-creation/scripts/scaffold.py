"""Materialize one audited starter into a new or empty sibling directory. Never run it."""
import argparse
import json
from pathlib import Path
import runpy
import stat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
target = runpy.run_path(str(HERE / "check_target.py"))
PRODUCTS = "templates/products/"
JAVA = "src/main/java/example/StockDesk.java"
KT = "app/src/main/java/example/stockdesk/"
ANDROID_TEST = "app/src/test/java/example/stockdesk/InventoryTest.kt"


def recipe(base, names, subject, checks, commands, *, extras=None, ui=()):
    files = {p: base + "/" + p for p in names.split()}
    files.update(extras or {})
    graph = {"symbol:core": {"files": subject.split(), "needs": []}}
    upstream = "symbol:core"
    if ui:
        graph["component:client"] = {"files": list(ui), "needs": [upstream]}
        upstream = "component:client"
    graph["check:contract"] = {"files": checks.split(), "needs": [upstream]}
    return files, graph, commands


PRESETS = {
    "spring-vue": recipe(PRODUCTS + "spring",
        f"pom.xml package.json {JAVA} Check.java ui/index.html ui/app.mjs check.py",
        JAVA, "Check.java check.py",
        "JDK 21、Maven、pnpm。运行 pnpm install --frozen-lockfile --ignore-scripts，"
        "再运行 python check.py 和 mvn spring-boot:run。浏览 http://127.0.0.1:8080/ 。"
        "初始 8 件，超额应保留余额。此版仅单进程内存，重启会重置。",
        extras={"pnpm-lock.yaml": "tests/gui/tauri/pnpm-lock.yaml"}, ui=["ui/index.html", "ui/app.mjs"]),
    "axum": recipe(PRODUCTS + "axum", "Cargo.toml Cargo.lock src/main.rs schema.sql",
        "schema.sql src/main.rs", "src/main.rs",
        "cargo test --locked。仅在一次性本机 PostgreSQL 上设置 TEST_POSTGRES 连接参数后，"
        "运行 cargo test --locked -- --ignored。设置 LOCAL_POSTGRES 指向独立的本地开发库，"
        "cargo run --locked 会建表。在 127.0.0.1:3000 向 /reservations 提交 JSON，"
        "字段为 request_id 和 units。同键同量返回 200，改量返回 409。仅演示本机无 TLS 连接。"),
    "fastapi": recipe(PRODUCTS + "python", "requirements.txt api.py test_api.py",
        "api.py", "test_api.py",
        "在 Python 3.11+ 虚拟环境中运行 python -m pip install -r requirements.txt，"
        "再运行 python test_api.py 和 python -m uvicorn api:create_app --factory。"
        "SQLite 3.35+。访问 http://127.0.0.1:8000/docs ，用 order 与 units 提交出库。"
        "同一订单重放返回首次回执，重启后检查 /stock。"),
    "egui": recipe("tests/desktop", "Cargo.toml Cargo.lock src/main.rs", "src/main.rs", "src/main.rs",
        "cargo test --locked，cargo run --locked -- --smoke，再运行 cargo run --locked。"
        "输入一组整数，核对合计、取消、错误重试和窄窗口。需要图形环境。"),
    "tauri-vue": recipe("tests/gui",
        "Cargo.toml Cargo.lock model/Cargo.toml model/src/lib.rs iced/Cargo.toml iced/src/main.rs "
        "slint/Cargo.toml slint/src/main.rs tauri/Cargo.toml tauri/build.mjs tauri/build.rs "
        "tauri/package.json tauri/pnpm-lock.yaml tauri/src/main.rs tauri/tauri.conf.json "
        "tauri/ui/app.mjs tauri/ui/index.html tauri/ui/style.css",
        "model/src/lib.rs tauri/src/main.rs", "model/src/lib.rs tauri/src/main.rs",
        "需要系统 WebView、Rust 桌面构建依赖及 pnpm。在 tauri 下运行 "
        "pnpm install --frozen-lockfile --ignore-scripts 和 node build.mjs。回到根目录运行 "
        "cargo test --locked -p batch-model -p batch-tauri，再运行 cargo run --locked -p batch-tauri -- --smoke。"
        "移除 -- --smoke 即可交互。附同模型的 batch-iced 与 batch-slint 对照入口。",
        ui=["tauri/ui/app.mjs", "tauri/ui/index.html", "tauri/ui/style.css"]),
    "android": recipe(PRODUCTS + "android",
        f"settings.gradle.kts build.gradle.kts gradle.properties app/build.gradle.kts "
        f"app/src/main/AndroidManifest.xml {KT}Inventory.kt {KT}MainActivity.kt {ANDROID_TEST} checks/InventoryCheck.kt",
        KT + "Inventory.kt", ANDROID_TEST + " checks/InventoryCheck.kt",
        "用 JDK 17、Gradle 8.14.3 和 Android SDK 36 运行 gradle :app:testDebugUnitTest :app:assembleDebug。"
        "用 Android Studio 在模拟器上检查旋转、非法输入、超额后重试。初始 8 件，未接持久存储。",
        ui=[KT + "MainActivity.kt"]),
    "polyglot": recipe("tests/labs",
        "Stock.java Stock.kt stock.rs stock_api.py Cargo.toml Cargo.lock batches.rs stock.ts check.mjs "
        "package.json pnpm-lock.yaml tsconfig.json page.ts Balance.vue verify-vue.mjs run.py "
        "browser.ts Order.vue Dispatch.vue dispatch.ts",
        "Stock.java Stock.kt stock.rs stock_api.py", "run.py check.mjs verify-vue.mjs",
        "先在独立环境准备 requirements.txt、JDK、Kotlin 编译器及协程包、Rust 和 Clippy、Node 与 pnpm。"
        "运行 python -m pip install -r requirements.txt、cargo fetch --locked、"
        "pnpm install --frozen-lockfile --ignore-scripts，再运行 "
        "python run.py --java-home <JDK> --kotlin-home <Kotlin>。"
        "验证各语言的余额一致、TypeScript 能消费所有结果、Vue 状态能更新。",
        ui=["stock.ts", "page.ts", "Balance.vue"],
        extras={"requirements.txt": PRODUCTS + "python/requirements.txt"}),
}

IGNORE = """target/
node_modules/
.gradle/
build/
__pycache__/
.venv/
*.sqlite*
.env*
local.properties
tauri/dist/
tauri/gen/
tauri/icons/
"""


def render(name, root=ROOT):
    files, graph, instructions = PRESETS[name]
    outputs = {}
    for dest, source in files.items():
        for item in (dest, source):
            path = Path(item)
            if path.anchor or path.as_posix() != item or any(p.startswith(".") or ":" in p for p in path.parts):
                raise ValueError("模板路径无效")
        src = root / source
        target["directory"](src.parent, required=True)
        info = src.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("模板只能使用普通独立文件")
        outputs[dest] = src.read_bytes()
    if any(path not in outputs for row in graph.values() for path in row["files"]):
        raise ValueError("证据图缺少来源")
    outputs["impact.json"] = (json.dumps(graph, indent=2) + "\n").encode()
    handoff = (f"# {name} 开发交接\n\n状态为已生成，尚未执行。仅在独立开发环境验证。\n\n"
               + instructions + "\n\n首次通过后记录版本、命令和预期结果。改动前保存 impact.json 对应的快照，"
               "复工时检查差异并复跑受影响用例。扩展业务时同步新增的依赖与验收入口。\n")
    outputs["HANDOFF.md"] = handoff.encode()
    outputs[".gitignore"] = IGNORE.encode()
    return outputs


def generate(name, dest, references=()):
    dest = Path(target["check_target"](dest, [ROOT, *references])["target"])
    outputs = render(name)
    dest.mkdir(parents=True, exist_ok=True)
    target["check_target"](dest, [ROOT, *references])
    for rel, data in outputs.items():
        path = dest / rel
        for parent in reversed(path.relative_to(dest).parents):
            directory = dest / parent
            directory.mkdir(exist_ok=True)
            target["directory"](directory, required=True)
        with path.open("xb") as stream:
            stream.write(data)
    return {"preset": name, "files": len(outputs), "verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=PRESETS)
    parser.add_argument("destination")
    parser.add_argument("--reference", action="append", default=[])
    args = parser.parse_args()
    try:
        print(json.dumps(generate(args.preset, args.destination, args.reference)))
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(f"未完成生成，保留已有文件。请核对路径与模板后换空目录重试 ({type(exc).__name__})")
