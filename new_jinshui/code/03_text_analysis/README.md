# Text Analysis Layer

这一层预留给后续年报文本分析。

推荐先做“税收征管感知”，再做“管理层悲观情绪”。

## 推荐变量

- `TaxAttention`：税收征管感知。关键词可围绕税务、稽查、发票、金税、征管、纳税信用、税务风险、税务合规。
- `Pessimism`：管理层悲观情绪。可以用中文金融情绪词典或 LLM 辅助打分。
- `ShortTermism`：管理层短视主义。建议作为补充，不作为主机制。

## 合并口径

文本变量建议按 `stkcd year` 合并到 `data/processed/analysis_panel_with_absda.dta`。

