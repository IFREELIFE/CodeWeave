# CodeWeave v6.0.0 验证记录

基线是 [v5.2.0](https://github.com/IFREELIFE/CodeWeave/tree/90bd054c86883a8a54b9be62f11434a4278a0c84)。保留 34 个技能入口。下表来自同一台 Windows 主机，用 v6 的同一组输入分别检查旧版和新版独立目录。

| 检查 | v5.2 | v6.0 | 解释 |
|---|---:|---:|---|
| 新增 24 条请求，候选及顺序完全匹配 | 10/24 | 24/24 | 41.7% 到 100%，增加 58.3 个百分点 |
| 6 条明确声明的跨模块依赖 | 0/6 | 6/6 | 两版均未额外报边 |
| 6 种合成敏感字段被发布预检拦截 | 2/6 | 6/6 | 补上 4 种写法，不能替代专用扫描 |
| 索引丢失 | 未发现 | 拒绝接入 | 仍允许卸载 |
| 格式错误的答卷 | 整批中断 | 逐份判无效 | 保留其余结果 |
| 不加锁的库存扣减反例 | 误通过 | 检出 | 按 Python 执行行插入第二个请求 |
| Rust 界面源码无法编译 | 未验证 | 判失败 | 环境缺少工具仍标为未验证 |

在两个已审查的仓库目录上分别运行下列命令。每次传入独立的目录，使用同一份 v6 检查脚本。Python 需有 PyYAML，判分需 rustc 和 Node，Windows 接入样例需允许临时目录联接。脚本会执行目标目录的代码。

```powershell
python -I -B -X utf8 tests/v6/measure.py $checkout
python -I -B -X utf8 tests/v6/check_upgrade.py $checkout
```

这些输入针对已知不足设计，参与了修复。旧版 328 项和新增 24 项共同进入 `python scripts/evaluate.py`。依赖样例覆盖 Cargo 工作区继承、目标平台依赖、两种 Gradle 项目路径、uv 路径列表、Poetry 分组。动态生成的依赖仍需检查构建结果。

## 从新项目到复工

[生成器](skills/project-creation/scripts/scaffold.py)提供 spring-vue、axum、fastapi、egui、tauri-vue、android、polyglot。生成只复制白名单文件，不安装和运行依赖。每套都有 HANDOFF.md、impact.json 和回归入口。正常接手还要检查 Git 分支、未提交改动和约束变化。

`python tests/v6/lifecycle.py` 在临时目录生成三个项目，先验证正常行为，再用独立进程保存和比较快照。修改比较条件造成恰好用完库存或数量为零时行为错误，检查能否定位受影响测试。恢复实现并增加回归用例，再次运行并检查快照稳定性。三套均通过。

| 项目 | 本机演练内容 | 尚未覆盖 |
|---|---|---|
| Spring Boot + Vue | JDK 21 目标、HTTP 接口、负数与刚好耗尽，Chrome 与 Edge 的冲突、重试和刷新 | 多账户、持久存储 |
| FastAPI + SQLite | 真实 HTTP 请求、并发重放、冲突、重启读取、零值输入 | 多主机部署 |
| egui | Rust 测试、零数量边界与原生窗口单独验证 | 发行版签名与安装 |
| Tauri + Vue | 通过共享源码运行 WebView、表单和 Rust IPC | 打包分发 |
| Android Compose | 编译并运行 Kotlin 库存模型 | 真机、模拟器和旋转恢复 |
| Axum | 编译、输入边界，另设独立 PostgreSQL 集成用例 | 连接池与故障转移 |
| 多语言 | Java、Kotlin、Rust、Python、JS 的结果由 TypeScript 消费，Vue 状态验证 | 真实生产流量 |

演练沿用本机已缓存的工具与包。需要 JAVA_HOME、KOTLIN_HOME、pnpm、Rust 及对应 Python 环境。Spring 使用 tests/labs/spring_check.py 列出的本地 JAR。另用 Playwright 运行 `python tests/v6/spring_browser.py`，核对 360 像素的 Chrome 和 1200 像素的 Edge。原有三条集成流程也已复跑，覆盖订单、后台任务和断线同步。这些是自建小项目，未验证长期客户项目或新的独立模型会话。

## 验证深度

- [七栈](tests/stacks/README.md)正常副本共 21 项检查。单点错误副本在各自首条检查均未暴露异常，后续断言检出 14/14。这个对照只比较同一批样例的浅层和深入检查。
- [桌面](tests/gui/README.md)覆盖范围从原生 egui 一种扩展到四种。egui 测试从 4 个增加到 6 个，覆盖 12 组文本裁切检查。Tauri 用真实隐藏窗口，iced 测消息与视图构造，Slint 测组件回调。
- [服务](tests/services/README.md)中 SQLite 四个进程退出点未导致重复记账。MySQL 8.0.46 争抢只有一方成功，接管后旧确认成功数为 0，回执 1 条。[首轮 GitHub 验证](https://github.com/IFREELIFE/CodeWeave/actions/runs/52400389939)通过 Windows 回归、PostgreSQL、Redis、Axum 集成和 Android 调试构建，成功渲染 Kubernetes Job。后续增加 Maven 独立构建，结果见[发布工作流](https://github.com/IFREELIFE/CodeWeave/actions/workflows/verify.yml)。未部署集群。
- 输入“用 Java、Vue、TypeScript 创建库存管理系统”，`scripts/route.py --context-chars 2500` 把 3599 字符的四个入口分批，首轮 2481 字符，余下 1118 字符保留待查。这是阅读安排，未测算实际 Token、成本或速度变化。
- 本机核对[历史对照](tests/comparison/README.md)的冻结和交卷摘要，旧协议复现原成绩。新判分器复评同一批 24 份答卷，72 项仍通过。未发布原始答卷。没有新的随机分组实验，无法据此推算模型的项目成功率提升。
