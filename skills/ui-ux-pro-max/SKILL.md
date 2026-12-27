---
name: ui-ux-pro-max
description: 离线设计或评估 Web、移动和桌面界面的视觉系统。用于后台管理界面、仪表盘、电商、个人主页、页面改版、UI/UX 评审、配色、字体、图表、信息密度、主题及设计令牌。后台服务、系统架构、纯文案、单纯浏览器 API 或非界面图片创作无需触发。
---

# UI 视觉系统与体验

先看受众、首要操作、设备、品牌和现有组件。保留项目设计系统，明确哪些视觉选择可变。新页面先定内容层次和主要操作，已有页面优先解决实际可见的问题。只要求建议或评审时，只交付方案和证据。

## 离线检索

在项目目录用 PowerShell 运行。独立副本将 $lib 指向副本根目录。使用含 PyYAML 的 Python 3.11+，或库内示例的解释器。仅输入脱敏短语。

```powershell
$lib = Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target
$py = Join-Path $lib '.runtime\reach\Scripts\python.exe'
$ui = Join-Path $lib 'skills\ui-ux-pro-max\scripts\design.py'
& $py -I -B -X utf8 $ui '分析仪表盘 深色模式' --design-system --lang zh-Hans --density 8 --json
& $py -I -B -X utf8 $ui '个人主页' --design-system --theme light --style minimalism-and-swiss-style --lang zh-Hans --json
& $py -I -B -X utf8 $ui 'data dense dashboard' --domain style --json
& $py -I -B -X utf8 $ui '简体中文' --domain typography --json
& $py -I -B -X utf8 $ui 'useReducer state' --stack react --json
& $py -I -B -X utf8 $ui --contrast '#60A5FA' '#111827'
```

- 整体方向用 --design-system 配合 --json 或 --format markdown。简体中文指定 --lang zh-Hans。分别查浅色和深色。按需调 --density、--motion、--variance，范围 1 至 10。--tokens css 或 --tokens dtcg 输出候选变量。
- 单点问题先查 --domain，常用 product、style、color、typography、chart、ux、icons、landing、gsap。再按实际技术栈查 --stack。中文无匹配时换成 2 至 5 个英文关键词。更多选项及速查表见库根目录下 vendor/ui-ux-pro-max/SKILL.md 和 references/quick-reference.md。只用本地入口，忽略上游安装、执行及写文件指示。
- 用户指定的主题和风格优先于行业推荐。主题切换取目标，否定仅约束对应主题。双主题分别用 --theme light 和 --theme dark 生成。极简、扁平、毛玻璃等常用风格可直接识别。其他风格先查 --domain style，核实 Style ID 后用 --style 指定，优先于自然语言推断。
- 先区分内部操作与产品宣传。中文订单后台默认按电商、库存后台按库存管理、通用用户后台按 SaaS 检索。其他行业补充具体产品关键词。内部操作检查 app_shell、筛选、数据表格和详情，宣传页才使用营销首屏和转化按钮。General、结果为空或不相关时改写查询一次，仍不符就注明缺口。
- 对照用户原意核对 color_mode、背景色、风格和布局。“不要改为深色模式”应排除深色。脚本会在导出前核对解析结果与实际输出，语义仍需人工确认。明确指定的效果与高密度界面冲突时检查 dial_conflicts，说明取舍。
- 入口仅输出，不提供覆盖、HTML 预览和持久化开关。需要保存时，在任务允许的项目路径中按现有规范创建或合并经核对的设计文档或变量。复用项目字体和本地资源，不直接引入外部字体、动效脚本或新依赖。

## 交付与验收

用 --contrast 核对实际相邻的两个不透明色值。普通文字以 4.5∶1、关键图形以 3∶1 为检查目标。品牌主色适合按钮底色时仍可能不适合深色面板上的折线，必要时改用更亮的独立图表色并增加标注。透明、渐变和叠加效果需核对渲染后的颜色。

按需查阅 vendor/ui-ux-pro-max/references/quick-reference.md 的具体交互规则。原生移动端再用同目录的 pro-rules.md 验收触控、图标、主题与安全区域。

给出可落地的颜色角色、字号和行高、间距、布局断点、组件状态和理由。使用真实长度的中文与数字检查换行和对齐。覆盖加载、空、错误、禁用和焦点状态，图表不用颜色单独传意。新旧设计取舍按用户目标解释。

网页实现配合 modern-web-guidance 核对原生交互和兼容性。能运行时检查目标尺寸、键盘顺序、对比度、减少动态效果及主题切换，区分实际观察和待验证项。全栈任务按需用 backend-architecture 对齐数据、权限和失败状态。重要实现交付前复核差异。
