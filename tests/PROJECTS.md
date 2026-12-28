# 从需求到恢复的集成练习

下面三个独立业务流程共享 [labs](labs) 的编译环境，不依赖用户项目。脚本会构建并运行项目、启动本机进程和连接随机回环端口，先核实实验目录、解释器、依赖缓存与浏览器。演练只使用合成数据，无远程服务或生产发布。另有独立的 [Rust 桌面工程](desktop/README.md)。

## 复跑

Windows 上从库根执行。按 [环境记录](../vendor/TOOLS.md) 准备 Python、Node、pnpm、Cargo、JDK 和 Kotlin。设定 JAVA_HOME、KOTLIN_HOME 和临时变量 $mysqlBin 指向受信任的 MySQL 8.0 bin 目录。仅运行 jobs 可跳过 Java、Kotlin 与 MySQL。Python 需要 FastAPI、Pydantic、uvicorn、Playwright，浏览器项目使用已安装的 Chrome。离线缓存不足时单列未运行项。

```powershell
$lab = Join-Path $env:TEMP ("skills-labs-" + [guid]::NewGuid())
Copy-Item -LiteralPath .\tests\labs -Destination $lab -Recurse -ErrorAction Stop
Push-Location -LiteralPath $lab
try {
    pnpm install --offline --ignore-scripts --frozen-lockfile
    if ($LASTEXITCODE) { throw "准备依赖失败" }
} finally {
    Pop-Location
}
py -3 -I -B -X utf8 scripts/accept-labs.py $lab --java-home $env:JAVA_HOME --kotlin-home $env:KOTLIN_HOME
if ($LASTEXITCODE) { throw "基础演练失败" }
py -3 -I -B -X utf8 scripts/projects.py $lab all --java-home $env:JAVA_HOME --kotlin-home $env:KOTLIN_HOME --mysql-bin $mysqlBin
if ($LASTEXITCODE) { throw "项目演练失败" }
py -3 -I -B -X utf8 tests/bench/check_symbols.py (Join-Path $lab 'node_modules/typescript/lib/typescript.js')
```

可把 all 换成 orders、jobs 或 sync。每次创建单独的数据库或构建目录，退出时关闭自建的服务。$lab 由调用方保留用于后续调试。不要把 node_modules 或交接资料提交到源码库。基础与集成两轮核对同一演练源码摘要，不包含编译器、node_modules 和驱动脚本。

## A · 订单出库

[Vue 表单](labs/Dispatch.vue)提交到 [Spring Boot](labs/Fulfillment.java)。通过禁用 TCP 的临时 MySQL 共享内存通道测试。初始 5 件，匿名写入和零数量被拒绝。4 件出库已提交但页面收到 503，刷新后保留原键，用户确认重试。余额仍为 1，同键改量冲突。两个新请求抢最后一件，最终 0 件和 2 条流水。模拟损坏的待确认记录，阻止误发新订单。

仅用于同一标签页、单一操作者。生产项目另核对登录、租户与审计身份、跨设备请求查询和数据迁移。实验中的临时请求头由测试器注入，MySQL 命令行连接仅用于隔离测试，不复用现有数据库。没有测连接池、Redis 或生产认证。

## B · 批量任务

[FastAPI 入口](../scripts/projects.py)验证严格整数、范围和数量，启动 [Tokio 工作进程](labs/batches.rs)。每批最多 64 个任务、两个并行工作项，输出保留原顺序，平方值用十进制字符串跨越 JS 精度边界。两个慢批次占满进程名额后，新请求返回 429。超时返回 504，收回子进程，再执行两组满批请求。

这次只验证有界执行、拒绝和恢复。若任务改为外部写入，需要业务键、持久化状态和补偿。进程退出无法撤销已完成的写入。长期吞吐、P99 和进程池调优仍需专门压测。

## C · 离线操作恢复

[Kotlin/JVM](labs/Sync.kt) 在独立进程里记录待处理操作。另一个进程提交给 [FastAPI](labs/browser_check.py)，SQLite 提交后丢失响应。重启客户端，确认复用原请求，读回 2 件且只有一条流水。Vue 用完剩余 2 件，再同步时 409 保留本地待处理数据。

只演练单个待处理文件、单个操作者。实际 Android 项目还要验收 Room 迁移、进程被系统终止、旋转、权限和网络约束。

## 交接

面对下一轮需求，用[交接格式](../skills/project-planning/references/handoff.md)记录目标、版本化要求、未覆盖环境和允许的恢复动作。针对每个流程保留原先的故障重放条件。使用[里程碑](../skills/project-acceptance/references/milestone.md)时在跑测试之前固定要求，结果来自对应版本的原始输出。
