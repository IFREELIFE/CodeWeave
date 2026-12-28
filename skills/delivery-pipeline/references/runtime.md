# 运行证据核对

在受控环境先确认原始任务、目标工件、工具版本和进程实际退出码。仅在项目已授权时操作设备、服务或容器。用[只读脚本](../scripts/runtime_evidence.py)从标准输入读取 UTF-8 报告，上限 4 MiB。举例中的 `$code` 是产生报告的测试命令的退出码。

```powershell
Get-Content -Raw -Encoding utf8 $report | py -3 -I -B scripts/runtime_evidence.py compose --exit-code $code --project demo --service api api:1 --service db db:1
Get-Content -Raw -Encoding utf8 $report | py -3 -I -B scripts/runtime_evidence.py android --exit-code $code --minimum 5
```

- Compose 仅接受 `docker compose ps --all --format json` 的数组或逐行 JSON。限定单副本、持续运行、有健康检查的服务，逐一核对项目、服务、镜像引用、运行和健康状态。额外服务、缺项、重复、无健康检查均不通过。含一次性作业或多副本时另核每个实例。检查真实镜像摘要，不能从标签证明工件身份。
- Android 接受单次 `am instrument -w -r` 的标准状态块和 OK 总数。核对测试类、方法、启动与成功状态、预定最小数量和最终 -1。跳过、异常、重复或残缺会阻止通过。其他 Runner、自定义输出或缺失汇总时用已核实的原始 JUnit 和原生结果。另记录系统版本、设备类型、构建变体、APK 摘要和实际用例清单。真机与模拟器分别设验收项。
- 记录经过核实的独立检查组，结合项目验收的 summary 使用。工具退出 0 只证明所给格式和状态满足范围，不能证明命令确实执行。配置解析、合成报告和本机回环演练单列，不能用于填补真机和线上结果。

发布演练应先固定基准工件并核实实例版本，再试候选工件。健康通过后执行真实业务边界，失败时停止推进，按已授权的方案恢复原工件及兼容数据，复核版本和业务结果。脚本只检查输入，不执行回退。
