"""Preview skill suggestions locally. Never run skills or log the input."""
import argparse
import json
import re
import sys
import unicodedata
from functools import lru_cache

import yaml

from releases import ROOT, settings


def workflows(root=ROOT, *, config=None):
    rows = yaml.safe_load((root / "config/workflows.yaml").read_text(encoding="utf8"))
    names = set(settings(root) if config is None else config)
    titles, seen = set(), set()
    if not isinstance(rows, list) or not rows:
        raise ValueError("协作流程为空")
    for row in rows:
        title, primary, groups = row["title"], row["primary"], row["match"]
        follow = row.get("follow", {})
        if (not title or title in titles or primary in seen or primary not in names or primary in follow
                or not set(follow) <= names):
            raise ValueError(f"流程重名或技能引用有误 {title}")
        titles.add(title)
        seen.add(primary)
        if not isinstance(groups, list) or not groups:
            raise ValueError(f"缺少匹配条件 {title}")
        for words in [*groups, row.get("exclude", [])]:
            if not isinstance(words, list) or any(not isinstance(w, str) or not w.strip() for w in words):
                raise ValueError(f"匹配词有误 {title}")
        if any(not g for g in groups) or not all(isinstance(v, str) and v.strip()
                                                for v in [title, row["steps"], *follow.values()]):
            raise ValueError(f"条件或说明为空 {title}")
    if seen != names:
        raise ValueError(f"技能缺少主流程 {sorted(names - seen)}")
    return rows


def normalize(text):
    text = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    # Spaces at script boundaries are optional, but keep English words separate.
    return re.sub(r"(?<=[一-鿿]) (?=[a-z0-9])|(?<=[a-z0-9]) (?=[一-鿿])", "", text)


@lru_cache(maxsize=2048)
def keyword(word):
    # Only fixed rule words are cached, never task text.
    key = normalize(word)
    left = r"(?<![a-z0-9])" if key[0].isascii() and key[0].isalnum() else ""
    right = r"(?![a-z0-9])" if key[-1].isascii() and key[-1].isalnum() else ""
    return re.compile(left + re.escape(key) + right)


def contains(text, words):
    return any(keyword(word).search(text) for word in words)


# A limit covers all clauses, including an explicitly named network skill.
LOCAL_ONLY = re.compile(
    r"保密|机密|非公开|内部资料|内部仓库|私有|私人|内网|离线|断网|需登录|do not browse|without internet|"
    r"(?:不(?:得|许|要|准|能|可|需要|允许|用)?|严禁|禁止|勿|别|无需|避免)\s*"
    r"(?:使用|访问|连接|请求|调用|进行|向|在)?(?:任何|一切|所有|外部的?)?(?:网络|外网|公网|互联网|联网|连网|外联|上网|网上|在线检索|在线搜索)|"
    r"(?:只|仅)(?:允许|限|可|能|准)?(?:基于|依据|根据|使用|用|看|查看|检查|分析|审查|访问|读取|读查询|读|查询|查|在|以|从)?"
    r"(?:本地|本机)|"
    r"(?:请勿|勿|禁止|不要|别|不得|不许|不用|无需|不允许|不准|不能|严禁|不)\s*"
    r"(?:去|再)?(?:通过|查询|查|使用|用|访问|检索|搜|搜索|调用|浏览|点击|打开|看|去)"
    r"(?:任何|所有|一切)?(?:公开的?|外部的?|在线的?)?"
    r"(?:github(?! actions)|外部的?资料|网站|网页|链接|网址|外链|公网|youtube|v2ex|b站)|"
    r"(?<![a-z])(?:private|confidential|internal[ -]only|non[ -]public|do not (?:access|use) (?:the )?(?:internet|network)|"
    r"no (?:internet|network|web)|offline|local[ -]only)(?![a-z])")
BACKEND_OBJECT = re.compile(
    r"架构|接口|(?<![a-z0-9])(?:api|sql)(?![a-z0-9])|后端|数据库|服务拆分|服务端|事务|幂等|存储选型|"
    r"表结构|慢查询|查询计划|索引设计|测试|单测|重复写入|报错|故障|排查|调试|异常")
VISUAL_OBJECT = re.compile(
    r"界面|页面|设计稿|视觉|配色|色彩|布局|主题|[深浅暗]色模式|登录页|注册页|详情页|列表页|表单|改版|"
    r"仪表盘|看板|设计系统|全栈|(?<![a-z0-9])ui(?![a-z0-9])")
CONSUME = re.compile(r"(?:调用|对接|使用)(?:现有|已有)的?(?:接口|api)(?:契约)?")
REVIEW = ["审查", "评审", "审核", "review"]


def design_intents(text):
    """Separate the product being discussed from the requested deliverables."""
    backend, visual = [], []
    for clause in re.split(r"[,。;.!?\n]|(?:另外|另行|同时|并且|以及|并|和)(?=设计|规划|评审)", text):
        # Remove only the consumption phrase, retaining new design work around it.
        target = CONSUME.sub(" ", clause)
        if re.search(r"客户端.{0,10}(?:切到|切换到|迁移到|适配|接入)", target) and not re.search(r"设计|定义|新增接口", target):
            target = re.sub(r"(?:api|接口)契约", " ", target)
        if keyboard_work(clause):
            clause += " 界面设计"
        if re.search(r"(?:设计|规划|建模).{0,18}?(?:(?<![a-z0-9])api(?![a-z0-9])|接口|后端服务|后端任务|后端进程|数据库)"
                     r"|(?:评审|审查|审核)(?:一个)?后端服务(?!的?代码)", target):
            target += " 接口设计"
        backend.append(target)
        # A reference to an admin product alone does not request a UI design.
        combined = re.search(r"(?:管理后台|管理系统|后台)(?:与|和|及|以及|、)(?:后端|接口|api|数据库)", clause)
        if BACKEND_OBJECT.search(target) and not (VISUAL_OBJECT.search(clause) or combined):
            continue
        if re.search(r"(?:设计|规划|改版|美化).{0,12}(?:后台|管理系统|仪表盘|看板)", clause):
            clause += " 界面设计"
        visual.append(clause)
    return " ".join(backend), " ".join(visual)


def keyboard_work(text):
    return bool(re.search(r"(?:加上?|补充?|优化|改进|实现|修复).{0,10}(?:键盘导航|焦点管理|键盘无障碍)", text)
                and not re.search(r"(?:不|不要|禁止|无需)(?:加上?|实现|改动?).{0,8}(?:键盘|焦点)", text))


def engineering_intent(text):
    # Normalize actions locally so "不要补单测，改写这条 SQL" keeps its second request.
    text = re.sub(r"(?:只|仅)(?:审查|评审|审核)[^。;.!?]{0,12}(?:代码|提交|分支|差异|diff|pr)[^。;.!?]*",
                  " ", text)
    text = re.sub(r"列表结构|图表结构|报表结构|(?<=[订表])单(?=测试)", " ", text)
    text = re.sub(r"(?:排查|修复|复现|定位)(?:一下)?(?:这个|这次|程序|应用|线上|服务)?"
                  r"(?:报错|异常|崩溃|错误|bug(?![a-z0-9]))", "排查报错", text)
    text = re.sub(r"(优化|分析|改写|写)(?:一下)?(?:这[个条段份]|一[个条段份]|以下|下面的?)?sql(?![a-z0-9])",
                  r"\1sql", text)
    text = re.sub(r"(?:不(?:要|用|必|需要|做|涉及)?|无需|禁止|别)(?:再|做|进行|新增|编写|写|补充?|增加|运行|跑|修改|改)?"
                  r"(?:任何|新的?)?(?:(?:自动化|单元|集成|端到端|回归|e2e)?测试(?:用例)?|单测|调试|"
                  r"(?:边界|异常|兼容性|并发)(?:测试|用例)|"
                  r"排查(?:报错|故障|异常|bug|根因)?|定位根因|(?:优化|分析|改写|写)sql|sql优化|设计索引|"
                  r"数据库迁移|表结构|慢查询)", " ", text)
    text = re.sub(r"(?<![a-z])(?:do not|don't|no) (?:write |add |run )?(?:unit |regression |integration )?"
                  r"(?:tests?|debugging|debug)(?![a-z])", " ", text)
    text = re.sub(r"(?:运行|跑)(?:一下)?(?:现有|已有|原有)?的?(?:(?:单元|集成|回归|端到端|自动化)?测试|单测)(?!失败)",
                  " ", text)
    text = re.sub(r"(?:以太网|有线网络|网速|网口|网线|网络)(?:连接|速度)?测试失败", " ", text)
    if re.search(r"(?:排查|修复|复现|定位)[^,。;.!?]{0,12}(?:报错|异常|崩溃|故障|bug(?![a-z0-9]))", text):
        text += " 排查报错"
    if re.search(r"(?:设计|规划|优化|检查)[^,。;.!?]{0,12}数据库表(?!结构)", text):
        text += " 设计数据库表"
    if re.search(r"(?:sql|sqlite|数据库)[^,。;.!?]{0,12}(?:执行计划|索引)", text):
        text += " 数据库工程"
    if re.search(r"(?:补充?|编写|增加|设计)(?:一组|一些)?(?:边界|异常|兼容性|并发)(?:测试|用例)", text):
        text += " 补测试"
    if re.search(r"(?:排查|修复|定位)(?:kafka|队列|消息|事件|消费者|服务)?重复消费", text):
        text += " 排查报错"
    if re.search(r"(?:补充?|新增|增加|编写)(?:协程|异步|请求|任务)(?:取消|超时|重入|失败)测试", text):
        text += " 补测试"
    if re.search(r"(?:postgresql|mysql|sqlite|数据库).{0,14}表迁移", text):
        text += " 数据库工程"
    return text


def project_intents(text):
    """Recognize project work without treating every mention of a project as creation."""
    request = re.sub(r"(?:不要|不用|无需|不必|别|禁止)(?:再|做)?(?:继续开发|接手|分析|识别|规划|制定|创建|新建|初始化)"
                     r"[^,。;!?但]{0,18}", " ", text)
    identify = request
    if re.search(r"(?:画出?|绘制|生成|分析|梳理|查看).{0,12}模块依赖图", request):
        identify += " 梳理模块依赖"
    if re.search(r"(?:接手|接管|梳理|摸清|熟悉|了解)[^,。;!?]{0,14}(?:项目|仓库|工程|代码库|技术栈|模块结构)"
                 r"|(?:识别|分析|查看|检查)[^,。;!?]{0,14}(?:技术栈|工程结构|项目结构|模块依赖|调用链)"
                 r"|只读(?:分析|检查|查看|了解)[^,。;!?]{0,12}(?<!原)(?<!参考)(?<!源)(?:项目|仓库|工程|代码库)"
                 r"|(?:分析|评估|梳理|查找)[^,。;!?]{0,18}调用方", request):
        identify += " 接手工程"

    # Creating an artifact for a project does not imply creating the project itself.
    product = r"(?:项目|工程|应用|系统|工具|桌面软件|服务(?!器)|程序|网站|客户端|(?<![a-z])(?:app|cli)(?![a-z]))"
    create = re.sub(product + r"的?(?=单元测试|测试用例|文档|说明|配置文件|目录结构|开发计划|实施计划|建议|readme)",
                    " ", request)
    create = create.replace("设计系统", "设计规范")
    if re.search(r"生成(?:一个|一套)?.{0,32}(?:可运行|可启动|可编译)的?" + product, create):
        create += " 创建独立工程"
    if re.search(r"(?:空目录|新目录|独立目录)[^,。;!?]{0,24}重写|重写(?:一个)?(?:同款|同类|类似)" + product +
                 r"|(?:新建|创建|搭建|初始化|从零开发|从头开发)[^,。;!?]{0,28}" + product +
                 r"|(?:做|写|开发|实现)一(?:个|套|款)[^,。;!?]{0,16}(?:项目|应用|系统|网站|工具|客户端)"
                 r"|(?:实现|开发|做|写)[^,。;!?]{0,12}(?:同类|类似|相似)(?:的)?(?:项目|工程|系统|服务|工具|应用|程序)"
                 r"|\b(?:create|scaffold|bootstrap|build) (?:a |an |new ){1,2}[^,.;!?]{0,24}\b(?:project|app|cli|service)\b", create):
        create += " 创建独立工程"
    planning = request
    if re.search(r"交接(?:记录)?(?:继续|接着)(?:做|完成|实现|开发)", request):
        planning += " 项目规划"
    if re.search(r"(?:核对|更新|检查|恢复|同步)(?:项目|开发|任务|迭代)进度|任务依赖"
                 r"|(?:给|做|列|出|制定|提供)[^,。;!?]{0,10}(?:改造|开发|实施)方案"
                 r"|(?:项目|工程|开发).{0,22}拆(?:解|分|下|一下)?任务", request):
        planning += " 项目规划"
    scope = re.sub(r"(?:下(?:一|个)?(?:阶段|步|版本)|后续)[^,。;!?]*", "", text)
    plan_only = re.search(r"(?:只|仅)(?:需要?|要|给出?|做|提供)?(?:开发|改造|实施|项目)?(?:计划|规划|方案)|\bplan only\b", scope)
    if plan_only and re.search(r"项目|工程|应用|开发|系统|程序|服务|工具|\b(?:project|app|cli|service)\b", text):
        planning += " 项目规划"
    if re.search(r"继续项目开发|持续开发|(?:继续|接着|接续)(?:做|完成)(?:上次|昨天|之前|未完成)"
                 r"|(?:继续|接着|接续)(?:上次|昨天|之前|未完成)[^,。;!?]{0,16}(?:功能|项目|开发|工程|实现|工作)"
                 r"|(?:恢复|交接)[^,。;!?]{0,8}(?:开发|项目)?进度|拆解[^,。;!?]{0,10}开发任务", request):
        planning += " 项目规划"
    # A read-only reference can still be used to build a separate target.
    source = r"(?:原|参考|源)(?:项目|工程|目录|仓库|样例)"
    scope = re.sub(r"(?:参考|参照|仿照|从|基于)只读的?[^,。;!?]{0,16}(?:样例|示例|项目|工程|仓库)", "", scope)
    scope = re.sub(r"(?:只读(?:分析|查看|的)?|不(?:要)?改动?)" + source + "|" + source + r"(?:保持)?只读"
                   r"|只读的?(?:样例|参考目录)|read[ -]only (?:reference|example)", "", scope)
    if (plan_only or re.search(r"只读|仅分析|只分析|不(?:要|用)?(?:写入|改动?|写代码|创建|新建|落地)"
                               r"|如何(?:新建|创建|搭建)|\b(?:read[ -]only|do not create|no writes?)\b", scope)):
        create = ""
    return {"project-creation": create, "project-intelligence": identify, "project-planning": planning}


STACK_SKILLS = {"java-engineering", "rust-engineering", "python-engineering",
                "javascript-typescript", "vue-engineering", "kotlin-engineering"}


def rust_desktop_input(code):
    """Expand informal GUI requests only for Rust, without inferring project creation."""
    for clause in re.split(r"[,。;!?]", code):
        iced = re.search(r"(?<![a-z0-9])iced(?![a-z0-9]| (?:coffee|tea|latte|water)(?![a-z0-9]))", clause)
        if not (iced or contains(clause, ["egui", "eframe", "slint", "tauri"])):
            continue
        if re.search(r"文档|说明|教程|文章|建议|方案|只读|只分析|不写代码", clause):
            continue
        if re.search(r"编写|制作|(?:写|做)一?[个款套]", clause):
            return code + " rust 实现"
        if iced and contains(clause, ["桌面", "窗口", "界面", "gui"]):
            return code + " rust"
    return code


def specialist_inputs(text, rows, projects, names, stack):
    """Keep product scope separate from code actions and inferred stack hints."""
    practice = re.sub(r"(?:不改动?|不修改|保留)参考项目", " ", text)
    practice = re.sub(r"(?:禁止(?!依赖|路径)|不用|不要|不做|无需|不需要)[^,。;!?但]{1,25}", " ", practice)
    practice = re.sub(r"(?:只|仅)(?:改|修改|更新)[^,。;!?]{0,18}(?:文案|错别字|注释)", " ", practice)
    inputs = {n: practice for n, cfg in names.items() if cfg.get("origin") == "personal"}
    if re.search(r"(?:消息|事件|kafka|排查|修复|定位|处理|避免|防止)重复消费|死信队列", practice):
        inputs["distributed-systems"] = practice + " 幂等消费"
    if re.search(r"交接(?:记录)?(?:继续|接着)|(?:检查|比较|对比|核对).{0,8}交接前后", practice):
        inputs["project-continuity"] = practice + " 交接记录"
    if re.search(r"验收(?:一下|下|本次)?(?:这个|这次|当前|我的|本)?(?:工程|项目|里程碑|版本)"
                 r"|(?:项目|版本|工程)[^,。;!?]{0,10}(?:能否|能不能|是否可以)交付", practice):
        inputs["project-acceptance"] = practice + " 项目验收"
    if "重构前后" in practice:
        inputs["architecture-evolution"] = practice + " 架构演进"
        if "行为" in practice:
            inputs["reference-project-development"] = practice + " 行为对照"
    if re.search(r"(?:浏览器|页面|前端).{0,16}(?:数据库|落库|持久化).{0,10}(?:验收|测试|对账)", practice):
        inputs["contract-integration"] = practice + " 联调"
    if re.search(r"(?:字段|接口|契约|配置|模块)[^,。;!?]{0,10}(?:变更|调整|改名|更名|重命名|删除)的?影响", practice):
        inputs["change-impact-analysis"] = practice + " 变更影响"
    if re.search(r"(?:继续|接着|接续)(?:做|完成)?(?:上次|昨天|之前|未完成)[^,。;!?]{0,16}"
                 r"(?:功能|项目|开发|工程|实现|工作|任务)", practice):
        inputs["project-continuity"] = practice + " 恢复开发"
    if "依赖" in practice and re.search(r"(?:构建|发布|影响|执行|升级|改动|变更).{0,12}批次", practice):
        inputs["multi-repo-delivery"] = practice + " 依赖图"
    creation = next((r for r in rows if r["primary"] == "project-creation"), None)
    creating = creation and all(contains(projects["project-creation"], g) for g in creation["match"])
    if (creating or "重写" in practice) and re.search(
            r"(?:参考|参照|仿照|只读的?).{0,22}(?:工程|项目|样例|示例|仓库|系统|应用|桌面软件|版本|实现)", practice):
        inputs["reference-project-development"] = practice + " 参考开发"

    # Do not turn the language used by a reference into the target stack.
    code = re.sub(r"(?:参考|参照|仿照|(?:从|基于)只读的?)(?:(?!新建|创建|搭建|开发|实现|使用|改用)[^,。;!?]){0,18}?"
                  r"(?:项目|仓库|样例|示例|工程|应用|系统|桌面软件|版本|实现)",
                  " ", practice)
    if creating or "重写" in code:
        code += " 实现"
    if (stack and (creating or not re.search(r"只读|仅分析|只分析|不写代码|计划|规划|方案|read[ -]only|plan only", text))
            and re.search(r"实现|开发|编写|修复|排查|重构|优化|联调|编译|构建|debug|implement", code)):
        if not any(contains(code, r["match"][0]) for r in rows if r["primary"] in STACK_SKILLS):
            code += " 实现 " + " ".join(stack)
    if re.search(r"(?:仅|只)(?:做|进行)?(?:代码审查|审查代码|评审代码|识别技术栈|读识别)", code):
        code = ""
    if re.search(r"(?:只|仅)(?:写|编写|提供)(?:教程|说明|文档|介绍)", code) and not re.search(
            r"[,;。](?:另外|还要|再|同时)?(?:实现|开发|修复|编写代码)", code):
        code = ""
    inputs.update(dict.fromkeys(STACK_SKILLS, code))
    if re.search(r"客户端.{0,10}(?:切到|切换到|迁移到|适配|接入).{0,10}(?:api|接口)", code):
        inputs["javascript-typescript"] = code + " 实现"
    if keyboard_work(code):
        inputs["vue-engineering"] = code + " 交互"
    inputs["rust-engineering"] = rust_desktop_input(code)
    if contains(text, REVIEW) and not re.search("拆分|分拆|回退|提交到|冲突|分支合并", text):
        inputs["git-delivery"] = ""
    if not re.search(r"搜索|查找|查阅|查资料|检索|公开仓库|github\.com|搜寻", text):
        inputs["agent-reach"] = re.sub(r"github actions(?![a-z0-9])", " ", text)
    return inputs


def suggest(task, root=ROOT, *, offline=False, stack=()):
    names = settings(root)
    return select(task, workflows(root, config=names), names, offline=offline, stack=stack)


DENIED = re.compile(r"(?:请勿|勿|禁止|不要|不用|无需|不必|别|不允许|不得|不|do not|don't|never)\s*"
                    r"(?:(?:再|直接|自动)?(?:使用|启用|用|调用|选择|运行|加载|推荐|use|call)\s*)?"
                    r"(\$[a-z0-9-]+(?:\s*(?:、|和|或|以及|and|or)\s*\$[a-z0-9-]+)*)")


def select(task, rows, names, *, offline=False, stack=()):
    """Select from a single validated configuration, also used for batch evaluation."""
    # Preserve line breaks as clause separators before folding whitespace.
    task = normalize(";".join(task.splitlines()))
    offline = offline or bool(LOCAL_ONLY.search(task))
    if re.fullmatch(r"(?:请)?(?:继续完成|接着做|接着完成|继续做完)[。!.]?", task):
        task += " 恢复开发"
    if re.search(r"(?:按|根据|接着)(?:上次|之前|昨天)的?交接(?:记录)?(?:继续|接着)(?:改|做|写|开发|实现|完成)", task):
        task += ";继续项目开发"
    if (re.search(r"(?:昨天|上次|之前)(?:做到哪|做了一半|没做完).{0,30}(?:继续|接着)", task)
            and not re.search(r"学习|复习|上课|课程|不继续", task)):
        task += ";继续项目开发"
    # Keep global access limits, but don't apply a copy-only instruction to independent work.
    denied = {n for group in DENIED.findall(task) for n in re.findall(r"\$([a-z0-9-]+)", group)}
    task = DENIED.sub(" ", task)
    if contains(task, ["只改文案", "仅改文案"]):
        clauses = re.split(r"[;。!?]|,?(?=另外|另行)|,(?=(?:前端|后端|客户端|服务端)?"
                           r"(?:请|再|也)?(?:只改文案|仅改文案|核对|验收|补|写|修复|排查|实现|设计|重构|开发|新增|\$))", task)
        task = ";".join(c for c in clauses if not contains(c, ["只改文案", "仅改文案"]))
    projects = project_intents(task)
    independent = ";".join(p for p in re.split(r"[,;。!?]|另外|另行", task)
                           if not re.fullmatch(r"(?:前端|客户端|后端|服务端|移动端)(?:只|仅)(?:补|写)测试", p))

    def excluded(row):
        scope = independent if row["primary"] in {"project-acceptance", "systematic-debugging"} else task
        return contains(scope, row.get("exclude", []))

    eligible = [r for r in rows if r["primary"] not in denied and not excluded(r)
                and (r["primary"] != "project-creation" or projects["project-creation"])
                and not (offline and names[r["primary"]].get("network") == "public")]
    explicit = dict.fromkeys(n for n in re.findall(r"\$([a-z0-9-]+)", task) if n in names)
    if explicit:
        selected = []
        for name in explicit:
            row = next((r for r in eligible if r["primary"] == name), None)
            if row:
                selected.append(row)
        if selected or not all(offline and names[n].get("network") == "public" for n in explicit):
            return selected

    text = re.sub(r"后台(?=服务|进程|任务|作业|守护程序)", "后端", task)
    text = re.sub(r"设计系统(?=架构|容量|边界|存储|数据库)", "系统设计 ", text)
    text = re.sub(r"(?<![a-z0-9])(?:rest(?:ful)?|graphql)[ -]*api(?![a-z0-9])", "api", text)
    backend, visual = design_intents(text)
    if contains(visual, ["ui"]) and contains(text, REVIEW):
        visual += " 界面设计"
    review = re.sub(r"(?:不要|不做|无需|不用|不)(?:审查|评审|审核)(?:前端|后端)?代码", "", text)
    candidates = {"backend-architecture": backend, "ui-ux-pro-max": visual, "open-code-review-delegate": review}
    candidates.update(projects)
    candidates.update(specialist_inputs(text, eligible, projects, names, stack))
    engineering = engineering_intent(text)
    candidates.update(dict.fromkeys(("systematic-debugging", "automated-testing", "database-engineering"), engineering))
    matches = []
    for row in eligible:
        candidate = candidates.get(row["primary"], text)
        if all(contains(candidate, group) for group in row["match"]):
            matches.append(row)
    if any(r["primary"] == "ui-ux-pro-max" for r in matches) and contains(text, REVIEW):
        # A frontend design critique need not involve a Git diff.
        if not contains(review, ["代码", "code", "git", "提交", "差异", "diff", "分支", "pr", "工作区", "重构"]):
            matches = [r for r in matches if r["primary"] != "open-code-review-delegate"]
            if not contains(text, ["实现", "开发", "兼容", "无障碍", "键盘", "html", "css"]):
                matches = [r for r in matches if r["primary"] != "modern-web-guidance"]
    return matches


def describe(row):
    text = f"{row['title']} → {row['primary']}。{row['steps']}"
    for name, when in row.get("follow", {}).items():
        text += f" 配合 {name}（{when.rstrip('。')}）。"
    return text


def reading_plan(rows, limit, root=ROOT):
    """Bound the first read; never drop a matched responsibility."""
    if limit < 1:
        raise ValueError("预算必须为正数")
    used, entries, seen = 0, [], set()
    for row in rows:
        name = row["primary"]
        if name in seen:
            continue
        seen.add(name)
        path = f"skills/{name}/SKILL.md"
        size = len((root / path).read_text("utf8"))
        now = size + used <= limit
        if now:
            used += size
        entries.append(dict(name=name, entry=path, chars=size, phase="now" if now else "later"))
    return dict(budget=limit, planned=used, total=sum(e["chars"] for e in entries), entries=entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", help="仅输入脱敏短语，也可通过标准输入提供")
    parser.add_argument("--offline", action="store_true", help="禁止公开检索候选，包括点名技能")
    parser.add_argument("--stack", action="append", type=normalize, default=[],
                        choices=("java", "kotlin", "rust", "python", "py", "vue", "javascript", "typescript", "js", "ts"),
                        help="已核实的目标模块技术栈，可重复。仅为未指定语言的实现工作补充线索")
    parser.add_argument("--json", action="store_true", help="仅输出候选技能与相对入口，不回显请求")
    parser.add_argument("--context-chars", type=int, help="首轮正文字符预算。仅生成阅读顺序，未选入的责任仍须后续检查")
    args = parser.parse_args()
    matches = suggest(args.task if args.task is not None else sys.stdin.read(), offline=args.offline, stack=args.stack)
    if args.context_chars is not None:
        if args.context_chars < 1:
            parser.error("预算必须为正数")
        print(json.dumps(reading_plan(matches, args.context_chars), ensure_ascii=False))
        return
    if args.json:
        print(json.dumps([{"name": r["primary"], "entry": f"skills/{r['primary']}/SKILL.md"}
                          for r in matches], ensure_ascii=False))
        return
    if not matches:
        print("未命中预设流程，按索引和实际任务判断。")
    for row in matches:
        print(describe(row))


if __name__ == "__main__":
    main()
