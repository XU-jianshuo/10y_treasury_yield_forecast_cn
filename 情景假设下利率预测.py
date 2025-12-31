# -*- coding: utf-8 -*-
"""
中国10年期国债收益率预测（2026–2034）
方法：基于 2025 年末真实值锚定 + 趋势外推 + 蒙特卡洛模拟
作者：曦子
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import norm
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ======================
# 1. 加载并清洗数据
# ======================
df = pd.read_excel("经济指标数据_汇总单sheet.xlsx", sheet_name="Sheet1")
df.columns = ["date", "ust10y", "gov10y", "shibor1y", "cpi_yoy"]
df["date"] = pd.to_datetime(df["date"], format="%Y-%m")
df["year_month"] = df["date"].dt.to_period("M")
df = df.set_index("year_month").sort_index()

# 数值化处理
for col in ["ust10y", "gov10y", "shibor1y", "cpi_yoy"]:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# 处理缺失值
df.loc["2025-12", "cpi_yoy"] = df.loc["2025", "cpi_yoy"].mean()
df["shibor1y"] = df["shibor1y"].fillna(method='bfill').fillna(method='ffill')

# 构造衍生变量
df["short_rate"] = df["shibor1y"]
df["tp"] = df["gov10y"] - df["short_rate"]

# 获取 2025-12 实际观测值（关键锚点）
last_gov10y = df.loc["2025-12", "gov10y"]  # 1.858%
last_short = df.loc["2025-12", "short_rate"]  # e.g., 1.65%
last_tp = last_gov10y - last_short  # e.g., 0.208%

print(f"2025-12 锚点:")
print(f"  gov10y = {last_gov10y:.3f}%")
print(f"  short_rate = {last_short:.3f}%")
print(f"  TP = {last_tp:.3f}%")

# ======================
# 2. 设定未来情景路径（2026–2034）
# ======================
years = np.arange(2026, 2035)
n_years = len(years)

# 短端利率：从当前值缓慢下行（如 1.65% → 1.2%）
short_rate_path = np.linspace(last_short, 1.2, n_years)

# 期限溢价（TP）：从当前值向长期中枢回归（如 0.3%）
tp_long_run = 0.30        # 长期合理 TP（30bp）
decay_factor = 0.90       # 回归速度（0.9=较慢）
tp_path = tp_long_run + (last_tp - tp_long_run) * (decay_factor ** np.arange(1, n_years + 1))

# 名义利率 = short_rate + TP
nominal_deterministic = short_rate_path + tp_path

print(f"\n2026 年预测起点: {nominal_deterministic[0]:.3f}% (vs 2025: {last_gov10y:.3f}%)")
print(f"2034 年预测终点: {nominal_deterministic[-1]:.3f}%")

# ======================
# 3. 蒙特卡洛模拟（加入不确定性）
# ======================
np.random.seed(42)
n_sim = 10000
sim_results = np.zeros((n_sim, n_years))

# 历史波动率估计（使用过去5年年度波动）
historical_vol = df.loc["2019":"2025", "gov10y"].resample("Y").std().mean()  # 年度标准差
shock_std = historical_vol / np.sqrt(12)  # 月度标准差，用于模拟

for i in range(n_sim):
    # 对 TP 加随机扰动（主要不确定性来源）
    tp_shock = np.random.normal(0, shock_std, n_years)
    tp_sim = tp_path + tp_shock
    
    nominal_sim = short_rate_path + tp_sim
    sim_results[i, :] = nominal_sim

# 计算分位数
nominal_10 = np.percentile(sim_results, 10, axis=0)
nominal_50 = np.percentile(sim_results, 50, axis=0)
nominal_90 = np.percentile(sim_results, 90, axis=0)

# ======================
# 4. 绘图（确保与历史无缝衔接）
# ======================
# 历史数据：年度均值
hist_annual = df[df.index >= "2002-01"]["gov10y"].resample("Y").mean()
plt.figure(figsize=(14, 8))
plt.plot(hist_annual.index.year, hist_annual.values, 'o-', color='black', label='历史（年度均值）', markersize=4, linewidth=2)

# 预测区间
plt.fill_between(years, nominal_10, nominal_90, color='lightblue', alpha=0.4, label='预测区间（10%–90%）')
plt.plot(years, nominal_50, 'o--', color='red', label='预测中枢（50%分位）', markersize=6, linewidth=2)

# 添加垂直线标记 2025
plt.axvline(2025, color='gray', linestyle=':', alpha=0.7)
plt.text(2025.1, plt.ylim()[0] + 0.1, f"2025: {last_gov10y:.3f}%", fontsize=10, color='green')

plt.title('中国10年期国债收益率：历史与2026–2034年预测', fontsize=16)
plt.xlabel('年份', fontsize=12)
plt.ylabel('收益率（%）', fontsize=12)
plt.legend(fontsize=10)
plt.grid(True, linestyle='--', alpha=0.6)
plt.xticks(np.arange(2002, 2035, 2))
plt.tight_layout()
plt.savefig("CN_10Y_Forecast_Chart.png", dpi=300)
plt.show()

# ======================
# 5. 输出结果
# ======================
forecast_df = pd.DataFrame({
    "year": years,
    "nominal_central": np.round(nominal_50, 3),
    "nominal_lower": np.round(nominal_10, 3),
    "nominal_upper": np.round(nominal_90, 3)
})
forecast_df.to_excel("CN_10Y_Forecast_2026-2034.xlsx", index=False)

print("\n✅ 预测完成！文件已保存：")
print("1. CN_10Y_Forecast_Chart.png")
print("2. CN_10Y_Forecast_2026-2034.xlsx")