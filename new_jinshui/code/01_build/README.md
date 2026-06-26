# Build Layer

这一层负责把数据整理成唯一回归底表。

推荐从 raw 重建的顺序：

```powershell
python D:/经济学/jinshui/new_jinshui/code/01_build/run_all_build.py
```

分步运行也可以：

1. `00_check_raw_inputs.py`：检查原始数据是否齐全。
2. `10_build_firm_panel.py`：合并 CSMAR 公司层面宽底表，保留宽窗口。
3. `20_merge_city_policy.py`：合并地级市宏观、金税三期政策时点、Lerner。
4. `30_construct_variables.py`：构造商业信用、机制变量、控制变量。
5. `40_compute_absda.py`：计算修正 Jones 与陆建桥 ABS_DA，并生成政策前分组。
6. `50_make_analysis_samples.py`：切出论文窗口样本。

原则：

- `raw` 不动。
- `interim` 存每一步的宽底表。
- `processed` 存可回归底表。
- 不在早期清洗阶段切论文窗口，避免滞后项和稳健性缺年。
