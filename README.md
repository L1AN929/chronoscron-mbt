# ChronosCron-MBT — MoonBit 零依赖高精度 Cron 调度与冲突扫描引擎

- **参赛项目**：IDEA 研究院「MoonBit 线上开源黑客松」（个人参赛，Apache-2.0 开源协议）
- **核心特性**：采用最新 `moon.mod` / `moon.pkg` 模块格式、纯原生 MoonBit 强类型 `enum` 与模式匹配、零外部依赖，支持 `L` 月末、闰年 2 月 29 日、Sakamoto 星期算法与多任务分钟级并发拥堵扫描。
- **实测验证**：14/14 边界与日历用例全通；6 项定时任务 24 小时并发热点从 `12` 处（峰值 `6` 并发）经自动错峰降至 **`0` 处（峰值 `1` 并发）**。

## 编译与测试命令
```bash
moon fmt
moon check
moon test
python tests/cross_verify_14.py
```
