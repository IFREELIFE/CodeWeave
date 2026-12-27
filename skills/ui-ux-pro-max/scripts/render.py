"""Isolated read-only renderer for the pinned design database, called by design.py."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "vendor/ui-ux-pro-max/scripts"))
import design_system as engine


THEME = re.compile(
    r"(?:(?P<light>浅色|亮色|明亮|日间|白天|白色)|深色|暗色|夜间|黑暗|黑色)\s*(?:模式|主题|风格)"
    r"|(?:(?P<short_light>浅色)|深色|暗色)(?=$|\s|[，。,.、→]|切换|换成|转为|改成|改为|到|和|与)"
    r"|(?<![a-z0-9])(?:(?P<english_light>light)|dark|night)[ -]*(?:modes?|themes?|ui)(?![a-z0-9])",
    re.I)
CHANGE = r"(?:切换[到至为成]?|切到|改成|改为|换成|转为|变成|设为|设置为|(?:switch|change|convert)\s+to\b)"
NEGATIVE = re.compile(
    r"(?:不(?:想|要|用|需要|再|支持|是)?|别|无需|避免|取消|关闭|禁用|去掉|排除|拒绝|"
    r"(?<![a-z])(?:no|not|without|avoid|disable|don['’]t)\s+)\s*"
    rf"(?:{CHANGE}|使用|采用|开启|启用|选择|做成|用|加|use |using )?\s*$", re.I)
DESTINATION = re.compile(rf"(?:{CHANGE}|到|→|->|只要|优先|默认(?:用|为)?|(?<![a-z])to)\s*$", re.I)
STYLES = {
    "minimalism-and-swiss-style": r"极简|简约风|瑞士风|minimalis[mt]|swiss style",
    "glassmorphism": r"玻璃拟态|毛玻璃|glassmorphism",
    "neumorphism": r"新拟态|neumorphism",
    "neubrutalism": r"新粗野主义|neubrutalism",
    "brutalism": r"粗野主义|brutalism",
    "flat-design": r"扁平化|扁平风|flat design",
    "cyberpunk-ui": r"赛博朋克|cyberpunk",
    "bento-box-grid": r"便当盒|bento grid",
    "pixel-art": r"像素风|pixel art",
}


def theme_query(query, override):
    # Collect each mention separately. A negation only qualifies its own phrase.
    requested, targets, rejected = [], [], set()

    def collect(match):
        light = match["light"] or match["short_light"] or match["english_light"]
        mode = "light" if light else "dark"
        prefix = query[:match.start()]
        # In “不要把浅色模式改为深色模式” the negation applies to the destination.
        prefix = re.sub(rf"(?:把|将|从)\s*(?:浅色|亮色|深色|暗色)(?:模式|主题)?\s*(?={CHANGE}\s*$)", "", prefix)
        if NEGATIVE.search(prefix):
            rejected.add(mode)
        elif DESTINATION.search(prefix):
            targets.append(mode)
        else:
            requested.append(mode)
        return " "

    clean = THEME.sub(collect, query)
    if override:
        mode = override
    elif len(rejected) == 2:
        raise ValueError("深浅两种主题均被排除，请明确 --theme light 或 dark")
    elif rejected:
        mode = "light" if "dark" in rejected else "dark"
    elif targets:
        mode = targets[-1]
    elif len(set(requested)) > 1:
        raise ValueError("单次生成一个主题，请分别指定 --theme dark 和 --theme light")
    else:
        mode = requested[-1] if requested else None
    # Keep theme keywords out of product search. The engine strips explicit light
    # mode itself, and the reasoning override below handles dark mode.
    return clean.strip() + (" light mode" if mode == "light" else ""), mode


def style_request(query):
    positive = None
    excluded = set()
    patterns = "|".join(f"(?P<s{i}>{pattern})" for i, pattern in enumerate(STYLES.values()))
    for match in re.finditer(patterns, query, re.I):
        style = list(STYLES)[int(match.lastgroup[1:])]
        if NEGATIVE.search(query[:match.start()]):
            excluded.add(style)
        else:
            positive = style
    return positive, excluded


class Generator(engine.DesignSystemGenerator):
    """Apply preferences before palette, effects, provenance and token generation."""
    def __init__(self, query, mode, override):
        super().__init__()
        self.mode = mode
        preferred, self.excluded = style_request(query)
        self.chosen = self._resolve_style(override or preferred) if override or preferred else None
        if override and not self.chosen:
            raise ValueError("未知风格，请用 --domain style 查找有效的 Style ID")
        if self.chosen and self.chosen["Style ID"] in self.excluded:
            raise ValueError("指定风格同时被排除，请明确一种风格")
        if self.chosen and mode == "light" and not engine._style_suits_light_mode(self.chosen):
            raise ValueError("指定风格不适合浅色模式，请调整风格或主题")

    def _apply_reasoning(self, category, query):
        rule = super()._apply_reasoning(category, query)
        if self.mode:
            rule["preferred_mode"] = self.mode
        return rule

    def _select_best_match(self, results, priority_keywords, exclude_blur=False):
        if self.chosen:
            return dict(self.chosen)
        if self.excluded:
            results = [r for r in results if r.get("Style ID") not in self.excluded]
            priority_keywords = [k for k in priority_keywords
                                 if self._resolve_style(k).get("Style ID") not in self.excluded]
            if not results:
                results = [self._resolve_style(k) for k in ("minimalism-and-swiss-style", "flat-design",
                                                          "accessible-and-ethical") if k not in self.excluded]
        return super()._select_best_match(results, priority_keywords, exclude_blur)


def render(args):
    query, mode = theme_query(args["query"], args["theme"])
    generator = Generator(query, mode, args["style"])
    options = {key: args[key] for key in ("density", "motion", "variance", "lang", "direction", "ui_direction")}
    design = generator.generate(query, project_name=args["original"], **options)
    # Validate the final recommendation before exporting any format or tokens.
    if mode and design["color_mode"] != mode:
        raise ValueError("生成主题与目标不符，请核对 --theme 和风格")
    style_id = design["style"]["id"]
    if style_id in generator.excluded or (generator.chosen and style_id != generator.chosen["Style ID"]):
        raise ValueError("生成风格与指定条件不符，请核对 --style")
    if args["internal"] and design["source_derivations"]["pattern"] != "app_shell":
        raise ValueError("内部工具未生成管理布局，请检查是否混入营销页关键词")
    tokens = engine.build_design_tokens(design) if args["tokens"] else None
    if args["json"]:
        result = {"design_system": design, "persistence": None}
        if tokens is not None:
            result["tokens"] = tokens
        return json.dumps(result, ensure_ascii=False, indent=2)
    if args["tokens"] == "css":
        return engine.format_tokens_css(tokens)
    if args["tokens"] == "dtcg":
        return engine.format_tokens_dtcg(tokens)
    if args["format"] == "markdown":
        return engine.format_markdown(design)
    return engine.format_ascii_box(design)


if __name__ == "__main__":
    try:
        text = render(json.load(sys.stdin))
        print(text.rstrip("\n"))
    except (ValueError, engine.DataFileError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
