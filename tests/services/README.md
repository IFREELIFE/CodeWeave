# 消息和数据库演练

从仓库根运行 `python scripts/service_lab.py`。SQLite 使用两个独立库，四个子进程故意退出。检查回滚、超时重领、接管后迟到确认、重复投递、最终隔离与对账。逻辑时钟只用于复现事件顺序。增加 `--mysql-bin <Windows 的 MySQL 8 bin 绝对目录>` 可在临时数据目录启动私有 InnoDB 实例。

在 Linux 和 Docker Compose 上用固定镜像单独运行下面的任务。首次拉取镜像需要联网。脚本只连接各自容器内的临时 Unix 套接字。不要自行把它们接到现有数据库。

```sh
docker compose -f tests/services/compose.yaml run --rm --no-deps postgres
docker compose -f tests/services/compose.yaml run --rm --no-deps redis
kubectl kustomize tests/services
```

PostgreSQL 验证跳锁、回滚及重复业务键。Redis 验证缓存失效后的旧版本拒绝、AOF 正常重启、Stream 未确认消息接管与回放。此处模拟消费者消失，未模拟主从切换、断电和网络分区。最后一条命令只渲染 Job。集群运行前另查命名空间、网络策略、配额、镜像与调度权限。
