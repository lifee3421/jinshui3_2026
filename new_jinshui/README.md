# new_jinshui

这是“地方财政压力、税收征管数字化与企业商业信用收缩”论文的干净版工程目录。

旧项目里的原始数据和历史代码不移动、不覆盖。本目录只负责建立一套更清楚的论文复现链条。

## 目录逻辑

- `code/00_config/`：路径、控制变量、样本窗口等统一设置。
- `code/01_build/`：数据整理、变量构造、DID、ABS_DA 前定分组。
- `code/02_analysis/`：按论文顺序放回归代码。
- `code/03_text_analysis/`：后续年报文本分析预留位置。
- `data/interim/`：中间数据。
- `data/processed/`：可直接回归的数据。
- `data/final/`：最终归档数据。
- `output/tables/`：论文表格。
- `output/figures/`：平行趋势图、动态效应图。
- `output/logs/`：运行日志。
- `docs/`：变量说明、推进清单、写作备注。

## 推荐运行顺序

如果从 raw 重新构建数据，先运行：

```powershell
python D:/经济学/jinshui/new_jinshui/code/01_build/run_all_build.py
```

然后在 Stata 中运行：

```stata
do "D:/经济学/jinshui/new_jinshui/code/00_master.do"
```

如果暂时还没有完全从 raw 重建数据，可以使用旧项目中已经确认过的最终数据：

```stata
global USE_EXISTING_FINAL 1
do "D:/经济学/jinshui/new_jinshui/code/00_master.do"
```

## 当前主线

论文主线建议保持为：

1. 金税三期冲击企业商业信用供给，重点看 `Provided_Fund`。
2. `Net_TC` 与 `Occupied_Fund` 作为结构分解和辅助证据。
3. 机制看纳税时间柔性丧失与经营现金流收缩。
4. 异质性看 SOE、事前盈余管理、实际税负、市场势力、财政压力。
5. 稳健性看因变量替换、口径替换、平行趋势、事件研究。

## ABS_DA 使用原则

ABS_DA 主要作为“事前财务规范度/会计弹性依赖”的异质性变量，而不是和机制变量混在一起。

推荐做法：

- 用修正 Jones 模型计算企业年度 ABS_DA。
- 并入 2009 年数据作为 2010 年滞后项支持，但最终回归样本仍保留 2010-2018。
- 用 `year <= 2015` 的企业层面均值生成前定分组。
- 正文使用修正 Jones 分组，陆建桥扩展模型作为稳健性。
