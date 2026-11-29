
## NotoSerifSC-GB.woff2（2026-11-06）
思源宋体可变字体（OFL 1.1）裁成 GB2312 全部 6763 个汉字 + ASCII + 常用中文标点/上标/¥ 的子集，woff2 2.4MB。
原因：24MB 原版在并发渲染时个别标签页加载不上会静默退回黑体。用 fontTools.subset 裁的（populate(text=...)）。
剧本里用到 GB2312 之外的生僻字时要重新裁（加进 extra 字符串），否则那个字会落回系统宋体。

## 许可
这里的字体都是 SIL OFL 1.1：Noto Sans SC、Noto Serif SC（含裁出来的 NotoSerifSC-GB.woff2）、Lora。许可全文和版权声明在仓库根的 `LICENSES/`。
