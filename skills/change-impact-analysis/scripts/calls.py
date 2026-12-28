"""Find explicit Python imports of one top-level callable. Never import the project."""
import argparse
import ast
import json
from pathlib import Path
import stat


def inspect(root, files, module, symbol):
    root = Path(root).resolve(strict=True)
    if not symbol.isidentifier() or not all(k.isidentifier() for k in module.split(".")):
        raise ValueError("expected dotted module and identifier")
    if not 1 <= len(files) <= 100:
        raise ValueError("choose 1..100 source files")
    parent, _, leaf = module.rpartition(".")
    calls, gaps = [], []
    for name in sorted(set(files)):
        path = Path(name)
        if (path.suffix != ".py" or path.anchor or any(
                p.startswith(".") or ":" in p for p in path.parts)):
            raise ValueError("choose relative source files")
        current = root
        for part in path.parts:
            current /= part
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("link")
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 524288:
            raise ValueError("file")
        try:
            parsed = ast.parse(current.read_bytes())
        except (SyntaxError, ValueError, RecursionError):
            gaps.append([name, "syntax"])
            continue
        refs = set()
        for node in ast.walk(parsed):
            if isinstance(node, ast.ImportFrom):
                if node.level or any(a.name == "*" for a in node.names):
                    gaps.append([name, "relative_or_wildcard"])
                elif node.module == module:
                    refs.update(a.asname or a.name for a in node.names if a.name == symbol)
                elif parent and node.module == parent:
                    # from shop import stock [as s] -> stock.take() or s.take()
                    refs.update((a.asname or a.name) + "." + symbol for a in node.names if a.name == leaf)
            if isinstance(node, ast.Import):
                refs.update((a.asname or a.name) + "." + symbol for a in node.names if a.name == module)
        if path.with_suffix("").as_posix().replace("/", ".") == module:
            refs.add(symbol)
        for node in ast.walk(parsed):
            if isinstance(node, ast.Call):
                target = node.func
                chain = []
                while isinstance(target, ast.Attribute):
                    chain.append(target.attr)
                    target = target.value
                if isinstance(target, ast.Name) and ".".join([target.id, *reversed(chain)]) in refs:
                    calls.append([name, node.lineno, node.col_offset])
    return dict(candidates=sorted(calls), gaps=gaps, scope="explicit imports, shadowing not resolved")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root")
    p.add_argument("module")
    p.add_argument("symbol")
    p.add_argument("files", nargs="+")
    a = p.parse_args()
    try:
        result = inspect(a.root, a.files, a.module, a.symbol)
    except (ValueError, OSError, RecursionError, LookupError):
        p.error("check source selection")
    print(json.dumps(result))
    raise SystemExit(int(bool(result["gaps"])))
