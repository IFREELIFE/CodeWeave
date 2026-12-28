# 直接调用复核

在本技能目录执行，项目根只选择获准的真实目录，每次列出最多 100 个独立源码文件，每个不超过 512 KiB。不要传凭据、依赖目录或未经核实的联接。脚本不会加载项目构建脚本。

```powershell
py -3 -I -B scripts/calls.py $root service.orders debit service/orders.py api.py
node scripts/calls.mjs $compiler $root src/balance.ts debit src/panel.ts src/index.ts
```

Python 仅用标准库 AST，按顶层函数名和显式 import/as 建立候选。例如查 `service.orders` 的 `debit` 时，会识别 `from service import orders as o` 后的 `o.debit()`。再确认包没有用同名属性覆盖子模块。行号从 1 起，列为从 0 起的 UTF-8 字节偏移。作用域遮蔽可能误报，重导出、实例方法、动态调用和相对导入需另核。

JS/TS 的 $compiler 必须是独立核验过的 TypeScript lib/typescript.js 绝对路径。Node 会运行这个编译器，仅使用可信来源。脚本以内存文件表比对导出符号和命名空间、别名、重导出的直接调用。位置从 1 起，列以 UTF-16 计。无项目插件、标准库和路径别名，不能取代实际 tsconfig 下的编译。Vue 模板、反射、回调传递与未选文件另行核对。

两工具报告所发现的部分缺口，退出 1 时先补齐输入。输出为空也不能断言没有消费者。核实每个命中后再决定回归范围。跨语言接口另追踪序列化名、调用契约和集成测试。
