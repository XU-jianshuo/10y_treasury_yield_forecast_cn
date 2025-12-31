# -*- coding: utf-8 -*-
"""
战略资产配置：10年期国债收益率预测 (2026–2034)
方法：VAR + GARCH(1,1) 联合模型（处理时变波动率）
依赖：arch, statsmodels, numpy, pandas
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.vector_ar.var_model import VAR
from arch import arch_model
import matplotlib.pyplot as plt
import seaborn as sns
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
df = df.set_index("date").sort_index()

data_cols = ["ust10y", "gov10y", "shibor1y", "cpi_yoy"]
for col in data_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# 填充缺失值
cpi_2025_mean = df.loc["2025", "cpi_yoy"].mean()
df.loc["2025-12-01", "cpi_yoy"] = cpi_2025_mean
df["shibor1y"] = df["shibor1y"].fillna(method='bfill').fillna(method='ffill')

sample_df = df[df.index >= "2006-10"][data_cols].dropna()
print(f"建模样本：{sample_df.index.min()} 至 {sample_df.index.max()}")

# ======================
# 2. VAR 模型（均值方程）
# ======================
diff_df = sample_df.diff().dropna()[data_cols].astype('float64')
var_model = VAR(diff_df)
best_lag = var_model.select_order(12).aic or 2
var_results = var_model.fit(maxlags=int(best_lag), ic='aic')
print(f"VAR 滞后阶数: {best_lag}")

# 获取残差（用于 GARCH）
resid = var_results.resid  # shape: (T, 4)

# ======================
# 3. 对每个变量残差拟合 GARCH(1,1)
# ======================
garch_models = {}
garch_forecasts = {}

for i, col in enumerate(data_cols):
    print(f"拟合 {col} 的 GARCH(1,1)...")
    # 注意：GARCH 要求输入为一维序列
    r = resid.iloc[:, i].dropna()
    
    # 尝试 GARCH(1,1)，若失败则用常数波动率
    try:
        am = arch_model(r, vol='Garch', p=1, q=1, dist='normal')
        garch_fit = am.fit(disp='off')
        garch_models[col] = garch_fit
        
        # 预测未来 108 个月的条件方差
        forecast = garch_fit.forecast(horizon=108, reindex=False)
        sigma_t = np.sqrt(forecast.variance.values[-1])  # shape: (108,)
        garch_forecasts[col] = sigma_t
    except Exception as e:
        print(f"  GARCH 拟合失败 ({col}): {e}")
        # 回退到历史标准差
        sigma_const = np.full(108, r.std())
        garch_forecasts[col] = sigma_const

# ======================
# 4. 蒙特卡洛模拟（带时变波动率）—— 修复版
# ======================
np.random.seed(42)
n_sim = 2000  # 可先用 2000 加快调试
forecast_steps = 108
last_obs = sample_df.iloc[-1].values  # 2025-12 真实水平值

# 获取 VAR 的正确参数
intercept = var_results.intercept  # shape: (4,) —— 这是常数项！
coefs = var_results.coefs         # shape: (lag, 4, 4)

print(f"VAR intercept shape: {intercept.shape}")
print(f"VAR coefs shape: {coefs.shape}")

sim_gov10y = np.zeros((n_sim, forecast_steps))

for sim in range(n_sim):
    # 初始化：滞后窗口为最近 lag 期的差分值
    lag_diffs = diff_df.values[-int(best_lag):].copy()  # shape: (lag, 4)
    current_level = last_obs.copy()  # 水平值
    
    for t in range(forecast_steps):
        # --- 计算 VAR 预测的均值（差分）---
        mean_diff = intercept.copy()  # 起始为常数项
        for lag in range(int(best_lag)):
            # coefs[lag] 是 (4,4) 矩阵：当前变量 = sum_j coefs[lag][i,j] * y_{t-lag-1}[j]
            mean_diff += coefs[lag] @ lag_diffs[lag]
        
        # --- 添加 GARCH 时变冲击 ---
        shocks = np.random.normal(size=4)
        stds = np.array([garch_forecasts[col][t] for col in data_cols])
        shock_scaled = shocks * stds
        
        # 最终差分 = 均值 + 冲击
        new_diff = mean_diff + shock_scaled
        
        # 更新水平值
        current_level = current_level + new_diff
        sim_gov10y[sim, t] = current_level[1]  # gov10y
        
        # 更新 lag_diffs: 移除最早一期，加入最新一期
        if best_lag > 1:
            lag_diffs = np.vstack([lag_diffs[1:], new_diff])
        else:
            lag_diffs = new_diff.reshape(1, -1)

# ======================
# 5. 年度聚合与输出（保持不变）
# ======================
annual_sim = []
for year in range(2026, 2035):
    start_idx = (year - 2026) * 12
    end_idx = start_idx + 12
    annual_mean = sim_gov10y[:, start_idx:end_idx].mean(axis=1)
    annual_sim.append(annual_mean)
annual_sim = np.array(annual_sim).T

nominal_10 = np.percentile(annual_sim, 10, axis=0)
nominal_50 = np.percentile(annual_sim, 50, axis=0)
nominal_90 = np.percentile(annual_sim, 90, axis=0)


# ======================
# 5. 年度聚合与输出
# ======================
# 将月度模拟转为年度均值
annual_sim = []
for year in range(2026, 2035):
    start_idx = (year - 2026) * 12
    end_idx = start_idx + 12
    annual_mean = sim_gov10y[:, start_idx:end_idx].mean(axis=1)
    annual_sim.append(annual_mean)
annual_sim = np.array(annual_sim).T  # (n_sim, 9)

nominal_10 = np.percentile(annual_sim, 10, axis=0)
nominal_50 = np.percentile(annual_sim, 50, axis=0)
nominal_90 = np.percentile(annual_sim, 90, axis=0)

# 输出
final_df = pd.DataFrame({
    "year": np.arange(2026, 2035),
    "nominal_central": np.round(nominal_50, 2),
    "nominal_lower": np.round(nominal_10, 2),
    "nominal_upper": np.round(nominal_90, 2)
})
final_df.to_excel("CN_10Y_VAR_GARCH_Forecast.xlsx", index=False)

# ======================
# 6. 绘图
# ======================
hist_annual = df[df.index >= "2002-01"]["gov10y"].resample("Y").mean()

plt.figure(figsize=(12, 7))
plt.plot(hist_annual.index.year, hist_annual.values, 'o-', color='black', label='历史（年度均值）', markersize=4)
plt.fill_between(np.arange(2026, 2035), nominal_10, nominal_90, color='lightblue', alpha=0.4, label='VAR-GARCH 预测区间（10%–90%）')
plt.plot(np.arange(2026, 2035), nominal_50, 'o--', color='red', label='VAR-GARCH 预测中枢', markersize=6)
plt.axvline(2025, color='gray', linestyle=':', alpha=0.7)
plt.text(2025.2, plt.ylim()[0] + 0.1, "2025-12: 1.858%", fontsize=10, color='green')
plt.title('中国10年期国债收益率：VAR-GARCH 时间序列预测（含时变波动率）')
plt.xlabel('年份')
plt.ylabel('收益率（%）')
plt.legend()
plt.grid(True, linestyle='--', alpha=0.6)
plt.xticks(np.arange(2002, 2035, 2))
plt.tight_layout()
plt.savefig("CN_10Y_VAR_GARCH_Forecast.png", dpi=300)
plt.show()

print("\n✅ VAR-GARCH 预测完成！")
print("2026年预测中枢:", f"{nominal_50[0]:.2f}%")
print("2030年预测中枢:", f"{nominal_50[4]:.2f}%")