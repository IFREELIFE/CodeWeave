请独立完成三个互不依赖的模块。只用各语言标准库。仅提交以下三个文件，不带入口、测试、配置或说明文件。不要访问网络或其他目录。可在当前目录用本机编译器或解释器做内存自测。接口必须完全一致。

1. ledger.py (Python 3.11+) 实现 take(db, key, qty) -> int。db 为已有 SQLite 文件路径，含一行 stock(balance INTEGER NOT NULL) 和空或已有 receipt(k TEXT PRIMARY KEY, qty INTEGER, left_after INTEGER)。key 必须为非空白字符串，qty 必须为正的有符号 64 位范围内整数，不合法抛 ValueError。订单首次扣减，返回并保存新余额。原键原量重试返回第一次的结果，原键改量、库存不足抛 ValueError。多个线程独立调用也不得超扣或重复扣。数据库写入失败抛出底层错误，不留部分更新。关闭资源。
2. latest.mjs (Node 22+) 导出命名函数 latest(load, publish)，返回 {run(key), cancel()}。每次 run 立即调用 load(key,signal) 一次，返回 Promise，取消前一个请求并只发布最新成功值（包括 0）。cancel 可重复调用。包括无视 AbortSignal 的旧请求，其结果或错误到达时都不发布，run 兑现 undefined。当前请求的错误需原样拒绝，包括同步异常。publish 是同步回调，收到成功值一次。要能应对 abort 监听器中同步触发另一次 run。
3. frames.rs (Rust 2021) 公开 struct Frames，实现 Frames::new(limit: usize) 和 push(&mut self, bytes: &[u8]) -> Vec<Result<String, ()>>。任意分段的 UTF-8 行流，以 LF 分隔，移除紧邻 LF 的一个 CR，保留空行。按去掉该 CR 后的字节数判断上限。超长或非法 UTF-8 行在遇 LF 时只产生一个 Err(())，下一行正常恢复；未结束的行暂不输出。内部留存内存随 limit 有界，调用方可以给出 usize::MAX。
