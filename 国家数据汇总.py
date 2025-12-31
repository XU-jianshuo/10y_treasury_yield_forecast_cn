# -*- coding: utf-8 -*-
"""
四国（中、日、德、意）宏观指标整合分析：
1. 10年期国债收益率（月度）
2. 总和生育率 TFR（年度）
3. 老龄化率（65+人口占比，年度）

数据来源：
- 利率：FRED (JP/DE/IT) + AkShare (CN)
- TFR & 老龄化：World Bank
"""

import pandas as pd
import matplotlib.pyplot as plt
import os

plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

COUNTRY_MAP = {
    'JPN': 'Japan',
    'DEU': 'Germany',
    'ITA': 'Italy',
    'CHN': 'China'
}

# ==============================
# 1. 加载 FRED 利率（三国）
# ==============================
def load_fred_yield(filepath, country_name):
    if not os.path.exists(filepath):
        return pd.DataFrame()
    try:
        df = pd.read_csv(filepath, encoding='utf-8-sig')
        cols = df.columns.tolist()
        date_col = cols[0]
        value_col = cols[1] if len(cols) > 1 else cols[0]
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
        df = df[[date_col, value_col]].dropna()
        df.columns = ['date', country_name]
        df.set_index('date', inplace=True)
        return df.sort_index()
    except:
        return pd.DataFrame()

# ==============================
# 2. 加载中国利率（AkShare Excel）
# ==============================
def load_china_yield():
    path = "经济指标数据_多sheet.xlsx"
    if not os.path.exists(path):
        print("⚠️ 未找到 AkShare 生成的 Excel，请先运行 akshare数据提取.py")
        return pd.DataFrame()
    try:
        df = pd.read_excel(path, sheet_name="10年期中国国债收益率")[['年月', '中债']]
        df = df.dropna(subset=['中债'])
        df['date'] = pd.to_datetime(df['年月'], format='%Y-%m')
        df.set_index('date', inplace=True)
        return df[['中债']].rename(columns={'中债': 'China'})
    except Exception as e:
        print(f"❌ 中国利率加载失败: {e}")
        return pd.DataFrame()

# ==============================
# 3. 加载 World Bank 年度数据
# ==============================
def load_wb_indicator(filepath, indicator_name):
    if not os.path.exists(filepath):
        print(f"⚠️ 未找到 {filepath}")
        return pd.DataFrame()
    try:
        df = pd.read_csv(filepath, skiprows=4)
        year_cols = [str(y) for y in range(1960, 2025) if str(y) in df.columns]
        df = df[['Country Code'] + year_cols]
        df_long = df.melt(id_vars='Country Code', value_vars=year_cols,
                          var_name='year', value_name=indicator_name)
        df_long = df_long[df_long['Country Code'].isin(COUNTRY_MAP.keys())]
        df_long['country'] = df_long['Country Code'].map(COUNTRY_MAP)
        wb_df = df_long.pivot_table(index='year', columns='country', values=indicator_name)
        return wb_df
    except Exception as e:
        print(f"❌ WB 数据加载失败 ({filepath}): {e}")
        return pd.DataFrame()

# ==============================
# 主流程
# ==============================

# --- 利率 ---
yield_jp = load_fred_yield("IRLTLT01JPM156N.csv", "Japan")
yield_de = load_fred_yield("IRLTLT01DEM156N.csv", "Germany")
yield_it = load_fred_yield("IRLTLT01ITM156N.csv", "Italy")
yield_cn = load_china_yield()

all_yield = [df for df in [yield_jp, yield_de, yield_it, yield_cn] if not df.empty]
if all_yield:
    yield_df = all_yield[0]
    for df in all_yield[1:]:
        yield_df = yield_df.join(df, how='outer')
    yield_df.to_csv("output_yield_monthly.csv")
else:
    yield_df = pd.DataFrame()

# --- TFR ---
tfr_df = load_wb_indicator("API_SP.DYN.TFRT.IN_DS2_en_csv_v2_230.csv", "TFR")
if not tfr_df.empty:
    tfr_df.index.name = 'year'
    tfr_df.to_csv("output_tfr_annual.csv")

# --- 老龄化 ---
pop65_df = load_wb_indicator("API_SP.POP.65UP.TO.ZS_DS2_en_csv_v2_1568.csv", "Pop65_pct")
if not pop65_df.empty:
    pop65_df.index.name = 'year'
    pop65_df.to_csv("output_pop65_annual.csv")

# ==============================
# 可视化：三张子图
# ==============================
fig, axes = plt.subplots(3, 1, figsize=(14, 12), sharex=False)

# 1. 利率（月度 → 转年度平均用于绘图对齐）
if not yield_df.empty:
    yield_annual = yield_df.resample('Y').mean()
    for col in yield_annual.columns:
        axes[0].plot(yield_annual.index.year, yield_annual[col], label=col, linewidth=1.5)
    axes[0].set_title("10年期国债收益率（年度平均）", fontsize=12)
    axes[0].set_ylabel("收益率 (%)")
    axes[0].legend()
    axes[0].grid(True, linestyle='--', alpha=0.5)

# 2. TFR
if not tfr_df.empty:
    for col in tfr_df.columns:
        axes[1].plot(tfr_df.index, tfr_df[col], label=col, linewidth=1.5)
    axes[1].set_title("总和生育率（TFR）", fontsize=12)
    axes[1].set_ylabel("出生数/妇女")
    axes[1].legend()
    axes[1].grid(True, linestyle='--', alpha=0.5)

# 3. 老龄化
if not pop65_df.empty:
    for col in pop65_df.columns:
        axes[2].plot(pop65_df.index, pop65_df[col], label=col, linewidth=1.5)
    axes[2].set_title("65岁以上人口占比", fontsize=12)
    axes[2].set_ylabel("占比 (%)")
    axes[2].set_xlabel("年份")
    axes[2].legend()
    axes[2].grid(True, linestyle='--', alpha=0.5)

plt.tight_layout()
plt.savefig("four_countries_macro_comparison.png", dpi=300)
plt.show()

print("\n✅ 所有数据已保存：")
print("- output_yield_monthly.csv")
print("- output_tfr_annual.csv")
print("- output_pop65_annual.csv")
print("- four_countries_macro_comparison.png")