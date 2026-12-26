---
name: modern-web-guidance
description: 开发或审查 HTML、CSS、浏览器端 JavaScript 和框架中的前端交互时，离线检索现代 Web 实践。适用于响应式布局、弹窗、表单、动画、无障碍、性能、浏览器兼容与旧网页改造。纯后端、构建配置、文案修改和普通问答无需触发。
---

# 现代 Web 开发

在写代码或建议新依赖前，先查看现有组件、目标浏览器和项目规范。用下列本地入口检索，保持当前项目为工作目录。入口固定版本并关闭遥测，无需安装依赖。用户可以用中文描述需求。

```powershell
# 未配置目录联接的独立副本可直接将 $lib 设为副本根目录
$lib = Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target
$mwg = Join-Path $lib 'skills\modern-web-guidance\scripts\mwg.mjs'
node $mwg search "confirmation modal dialog"
node $mwg retrieve "dialog"
```

1. 将每项交互转为 2 到 5 个英文单词，分别检索。省略项目名、框架名和个人信息。如“删除前让我确认”对应上例。根据结果描述选择 ID，一次可用逗号分隔多个 ID。若提示已保存长文，读取提示中的本地文件。
2. 未命中时换一个具体组件名重试，再用 `node $mwg list --categories` 与 `node $mwg list -c forms` 查看相关类别。若 Node 不可用，直接查阅库内 `vendor\modern-web-guidance\skills\modern-web-guidance\guides` 下对应 Markdown。没有相关内容时继续处理任务，注明缺少依据的兼容性结论。
3. 根据项目约束采用原生能力，适配框架的生命周期、类型和服务端渲染。按项目浏览器支持范围决定降级方案。未指定时，以指南中的 Baseline Widely available 为基准，为未广泛支持的能力保留可用路径。涉及当前版本支持情况时复核最新官方资料。
4. 验证实际改动。交互检查键盘和焦点，布局检查窄屏，动画检查减少动态效果偏好。简述采用的 Modern Web Guidance 建议、实测结果和未验证项。

## 旧项目扫描

用户明确要求扫描旧写法或整体改造时，在目标项目运行 `node $mwg legacy-scan . --json`，也可将点替换为具体源码目录。逐条核对误报、第三方代码及必要的兼容回退。扫描只覆盖部分规则。仅要求评估时只报告。获准改造后，查阅相关指南再修改、复测和复扫。

## 本地维护

使用 Node.js 22 或更高版本。只通过本技能的入口运行 CLI，不调用上游在线安装命令。版本、许可及更新方式见库根目录下的来源记录 `vendor/modern-web-guidance/UPSTREAM.md`。
