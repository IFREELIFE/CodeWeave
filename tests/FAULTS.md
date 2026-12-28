# 可复现故障与观察点

使用临时项目与脱敏标识，不向工具输入原始日志。先保留失败结果，再复跑正常对照。以下演练定位行为，不能替代线上取证。

| 现象 | 可重复输入 | 关键观察 |
|---|---|---|
| 内存增长 | test_diagnose.py 的 lingering_callback | 删除页面后仍被回调持有，清除订阅后弱引用消失。另查原生分配 |
| 等待卡死 | test_diagnose.py 的 cycle_and_contention | 同一瞬间的互斥锁持有和等待，单向争用与双向环对照 |
| 数据库写失败 | test_diagnose.py 的 real_writer_lock | 独立连接报 SQLITE_BUSY，释放前一事务后重试成功 |
| 取消后无法继续 | test_diagnose.py 的 released_on_cancel，以及 desktop 的取消测试 | 等事件就绪后取消，检查锁释放和晚到结果 |
| 重复提交或展示 | test_outbox.py、bench/latest_check.mjs | 业务提交次数和 UI 发布次数分开查 |
| 构建通过但运行失败 | labs/browser_check.py 和 bench/check_symbols.py | 分开核对符号、真实模块导入、首个浏览器异常和挂载结果 |

## 离线诊断输入

从库根执行 `py -3 -I -B scripts/diagnose.py locks` 或 `writes`，用标准输入传 UTF-8 JSONL。最多 512 KiB、4096 行。标识只用不带隐私的短代号。退出 1 表示复核，2 表示输入问题。退出 0 只表示所给范围内未发现对应模式。

锁快照格式为 [线程,hold 或 wait,资源]，限同一时点的不可重入、独占、单目标等待。缺所有者标未知。例子如下。

```jsonl
["A","hold","r1"]
["B","hold","r2"]
["A","wait","r2"]
["B","wait","r1"]
```

写入轨迹格式为 [含租户域的业务键代号,动作,尝试号]。按可信因果顺序合并。begin 后是 commit、rollback 或 replay，成功或重放可再跟 ack。commit 只表示独立核实的真实业务写入，重复日志先去重。未确认结果可能是截断、在途或响应丢失，不能据此换键重试。

```jsonl
["T1_K1","begin","a"]
["T1_K1","commit","a"]
["T1_K1","begin","b"]
["T1_K1","replay","b"]
["T1_K1","ack","b"]
```
