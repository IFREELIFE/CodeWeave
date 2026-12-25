# Modern Web Guidance 1.0.5

本地快照来自 [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance/tree/f86bda736bdb4cf7391e097b74adb0c2c8b700d0) 和 [npm 1.0.5](https://registry.npmjs.org/modern-web-guidance/1.0.5)。只启用主技能，未安装浏览器扩展开发技能。

- GitHub 发布提交为 `f86bda736bdb4cf7391e097b74adb0c2c8b700d0`。主技能的 218 份 Markdown 与 npm 发行包完全一致，包括原版入口和 217 个指南文件。检索目录提供 17 类、216 个独立条目，`prompt-api.md` 与 `language-model.md` 内容相同。
- npm 发行包的 gitHead 为 `2dec81681c6730166f45a76ed27c0b202c148cf1`。按包根目录 package.json 识别发行版本。保留原始内层 package.json 与 skill-version.txt，二者有各自的版本号。
- 压缩包的 npm integrity 为 `sha512-/v3qjzCq5qJJT2WfILhMpBGwmkcYTYPW7RiXvdasHzjaAOZyhzdy7aVUb3/PxL43AcT8VJEIDnG1WE6YSyxqfQ==`。
- 保留 [Apache 2.0 许可](LICENSE) 和 [第三方声明](THIRD_PARTY_NOTICES)。上游文件原样保存。使用 [本地入口](../../skills/modern-web-guidance/scripts/mwg.mjs) 时，关闭本次进程的遥测和文件日志。直接执行上游 CLI 不受该设置控制。

## 更新和回滚

更新时检查上游发布记录，选择明确版本。在临时目录比对 GitHub 对应提交与 npm 同版本压缩包，校验 npm integrity。仅同步包中的 `skills/modern-web-guidance/`、根目录的 `package.json`、`LICENSE` 和 `THIRD_PARTY_NOTICES`，保留个人入口。检查遥测、依赖和参数是否变化，更新本记录。验证版本、搜索、读取、扫描及技能索引后，将这次更新单独提交到本地 Git。

用 `git log --oneline -- vendor/modern-web-guidance` 查找稳定版本。回滚前检查工作区，保留未提交的个人修改。只恢复所选提交中的上游目录与对应个人入口，重新验证后再提交。
