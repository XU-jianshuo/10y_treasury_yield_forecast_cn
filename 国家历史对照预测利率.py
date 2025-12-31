# -*- coding: utf-8 -*-
"""
中国利率回测与多路径模拟（2000–2045）
- 实际数据：2000–2025
- 模拟路径：2015–2045（基于日本、德国、意大利各自路径 + 均值）
- 拐点年假设：2010（t = year - 2010）
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ==============================
# 1. 加载清洗后数据
# ==============================
yield_df = pd.read_csv("output_yield_monthly.csv", index_col=0, parse_dates=True)

# 转年度平均
yield_annual = yield_df.resample('Y').mean()
yield_annual.index = yield_annual.index.year

# ==============================
# 2. 对齐函数（按拐点年）
# ==============================
def align_by_inflection(data_df, inflection_dict, max_t=40):
    aligned = {}
    for country, base_year in inflection_dict.items():
        if country not in data_df.columns:
            continue
        series = data_df[country].dropna()
        t_series = pd.Series(dtype=float)
        for year, value in series.items():
            t = int(year - base_year)
            if -10 <= t <= max_t:
                t_series[t] = value
        aligned[country] = t_series
    return pd.DataFrame(aligned).sort_index()

# 定义拐点年（用于对齐）
inflection_years = {
    'Japan': 1991,
    'Germany': 2000,
    'Italy': 2012,
    'China': 2025  # 仅用于对齐，不影响模拟
}

# 对齐利率数据
yield_aligned = align_by_inflection(yield_annual, inflection_years)

# ==============================
# 3. 构建模拟路径（假设中国拐点年 = 2010）
# ==============================
china_inflection = 2010
years_to_plot = range(2015, 2046)  # 2015 到 2045

# 初始化模拟字典
simulated = {
    'Japan':   pd.Series(index=years_to_plot, dtype=float),
    'Germany': pd.Series(index=years_to_plot, dtype=float),
    'Italy':   pd.Series(index=years_to_plot, dtype=float),
    'Mean':    pd.Series(index=years_to_plot, dtype=float)
}

# 填充各路径
for year in years_to_plot:
    t = year - china_inflection  # t = year - 2010
    values = []
    for country in ['Japan', 'Germany', 'Italy']:
        if country in yield_aligned.columns and t in yield_aligned.index:
            val = yield_aligned.loc[t, country]
            if pd.notna(val):
                simulated[country][year] = val
                values.append(val)
            else:
                simulated[country][year] = np.nan
        else:
            simulated[country][year] = np.nan
    # 均值路径
    if values:
        simulated['Mean'][year] = np.mean(values)
    else:
        simulated['Mean'][year] = np.nan

# ==============================
# 4. 获取中国实际数据（2000–2025）
# ==============================
real_china = pd.Series(dtype=float)
if 'China' in yield_annual.columns:
    real_china = yield_annual['China'].loc[2000:2025].dropna()

# ==============================
# 5. 绘图
# ==============================
plt.figure(figsize=(14, 7))

# 实际中国（2000–2025）
if not real_china.empty:
    plt.plot(real_china.index, real_china, 
             label='中国（实际）', color='red', linewidth=2.5, marker='o', markersize=4)

# 模拟路径（2015–2045）
plt.plot(simulated['Japan'].index,   simulated['Japan'],   label='模拟：日本路径',   color='blue',   linestyle='--', linewidth=1.8)
plt.plot(simulated['Germany'].index, simulated['Germany'], label='模拟：德国路径',   color='green',  linestyle='--', linewidth=1.8)
plt.plot(simulated['Italy'].index,   simulated['Italy'],   label='模拟：意大利路径', color='orange', linestyle='--', linewidth=1.8)
plt.plot(simulated['Mean'].index,    simulated['Mean'],    label='模拟：三国均值路径', color='purple', linestyle='-.', linewidth=2.2)

# 标注 2025 年
plt.axvline(2025, color='gray', linestyle=':', linewidth=1.2)
plt.text(2025.5, plt.ylim()[1] * 0.85, '2025（当前）', color='gray', fontsize=10)

# 图表设置
plt.title("中国10年期国债收益率：实际 vs 多国模拟路径（2000–2045）\n（假设中国拐点年=2010，对标日/德/意历史）", fontsize=13)
plt.xlabel("年份", fontsize=12)
plt.ylabel("收益率 (%)", fontsize=12)
plt.xlim(2000, 2045)
plt.grid(True, linestyle='--', alpha=0.5)
plt.legend(fontsize=11)
plt.tight_layout()

# 保存
plt.savefig("china_interest_rate_2000_2045_comparison.png", dpi=300, bbox_inches='tight')
plt.show()

# ==============================
# 6. 保存模拟数据
# ==============================
df_sim = pd.DataFrame(simulated)
df_sim.to_csv("simulated_china_paths_2015_2045.csv")
print("\n✅ 输出完成：")
print("- 图像：china_interest_rate_2000_2045_comparison.png")
print("- 模拟数据：simulated_china_paths_2015_2045.csv")