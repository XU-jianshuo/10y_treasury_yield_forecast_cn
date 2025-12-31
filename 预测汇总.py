# -*- coding: utf-8 -*-
"""
中国10年期国债收益率预测结果汇总（2026–2034）
三大方法 · 六条路径：
1. 结构性情景预测（Structural Scenarios）
2. 计量模型外推（Time Series Model）
3. 国际经验对标（International Benchmarking）→ 日/德/意 + 均值

输出：forecast_summary_2026_2034.xlsx
"""

import pandas as pd
import numpy as np
import os

# 设置目标年份
years = list(range(2026, 2035))  # 2026 到 2034（共9年）
summary_df = pd.DataFrame({"year": years})

# ==============================
# 方法1: 结构性情景预测（来自 情景假设下利率预测.py）
# ==============================
if os.path.exists("CN_10Y_Forecast_2026-2034.xlsx"):
    df_struct = pd.read_excel("CN_10Y_Forecast_2026-2034.xlsx")
    df_struct = df_struct.set_index("year")
    summary_df["Structural_Central"] = df_struct.loc[years, "nominal_central"].values
    summary_df["Structural_Lower"]   = df_struct.loc[years, "nominal_lower"].values
    summary_df["Structural_Upper"]   = df_struct.loc[years, "nominal_upper"].values
else:
    print("⚠️ 缺失文件：CN_10Y_Forecast_2026-2034.xlsx（结构性情景预测）")

# ==============================
# 方法2: 计量模型外推（来自 时间序列预测.py）
# ==============================
if os.path.exists("CN_10Y_VAR_GARCH_Forecast.xlsx"):
    df_ts = pd.read_excel("CN_10Y_VAR_GARCH_Forecast.xlsx")
    df_ts = df_ts.set_index("year")
    summary_df["TimeSeries_Central"] = df_ts.loc[years, "nominal_central"].values
    summary_df["TimeSeries_Lower"]   = df_ts.loc[years, "nominal_lower"].values
    summary_df["TimeSeries_Upper"]   = df_ts.loc[years, "nominal_upper"].values
else:
    print("⚠️ 缺失文件：CN_10Y_VAR_GARCH_Forecast.xlsx（计量模型外推）")

# ==============================
# 方法3: 国际经验对标（来自 国家历史对照预测利率.py）
# ==============================
if os.path.exists("simulated_china_paths_2015_2045.csv"):
    df_bench = pd.read_csv("simulated_china_paths_2015_2045.csv", index_col=0)
    
    # 兼容 pandas >= 2.0：确保索引为整数年份
    if not np.issubdtype(df_bench.index.dtype, np.integer):
        df_bench.index = df_bench.index.astype(int)
    
    # 提取四条对标路径
    summary_df["Benchmark_Japan"]    = df_bench.loc[years, "Japan"].values
    summary_df["Benchmark_Germany"]  = df_bench.loc[years, "Germany"].values
    summary_df["Benchmark_Italy"]    = df_bench.loc[years, "Italy"].values
    summary_df["Benchmark_Average"]  = df_bench.loc[years, "Mean"].values
else:
    print("⚠️ 缺失文件：simulated_china_paths_2015_2045.csv（国际经验对标）")

# ==============================
# 保存结果
# ==============================
output_file = "forecast_summary_2026_2034.xlsx"
summary_df.to_excel(output_file, index=False, float_format="%.4f")

print("\n✅ 预测结果汇总完成！")
print(f"📁 输出文件：{output_file}")
print("\n📊 包含三大方法：")
print("  1. Structural_*     → 结构性情景预测")
print("  2. TimeSeries_*     → 计量模型外推")
print("  3. Benchmark_*      → 国际经验对标（日/德/意/均值）")
print("\n🔍 数据范围：2026 – 2034 年")

# 可选：打印预览
print("\n📋 前3年预览：")
print(summary_df.head(3).to_string(index=False))