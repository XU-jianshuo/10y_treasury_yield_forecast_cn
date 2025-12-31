import akshare as ak
import pandas as pd
from datetime import datetime
import openpyxl

def get_us_bond_data():
    """获取10年期美债收益率数据"""
    bond_zh_us_df = ak.bond_zh_us_rate(start_date="19901219")
    bond_zh_us_df["日期"] = pd.to_datetime(bond_zh_us_df["日期"], errors="coerce")
    bond_us_10y_df = bond_zh_us_df[["日期", "美国国债收益率10年"]].copy()
    bond_us_10y_df = bond_us_10y_df.dropna(subset=["美国国债收益率10年"])
    bond_us_10y_2000 = bond_us_10y_df[bond_us_10y_df["日期"].dt.year >= 2000].copy().reset_index(drop=True)
    bond_us_10y_2000["年月"] = bond_us_10y_2000["日期"].dt.strftime("%Y-%m")
    bond_us_10y_month_end = bond_us_10y_2000.groupby("年月").tail(1).reset_index(drop=True)
    bond_us_core = bond_us_10y_month_end[["年月", "美国国债收益率10年"]].rename(columns={"美国国债收益率10年": "美债"})
    
    start_date = "2000-01"
    end_date = datetime.now().strftime("%Y-%m")
    all_periods = pd.period_range(start=start_date, end=end_date, freq="M").astype(str)
    all_periods = pd.DataFrame({"年月": all_periods})
    
    return all_periods.merge(bond_us_core, on="年月", how="left")

def get_shibor_data():
    """获取1年期Shibor数据"""
    shibor_1y_df = ak.rate_interbank(
        market="上海银行同业拆借市场",
        symbol="Shibor人民币",
        indicator="1年"
    )
    shibor_1y_df["报告日"] = pd.to_datetime(shibor_1y_df["报告日"], errors="coerce")
    shibor_df = shibor_1y_df[shibor_1y_df["报告日"].dt.year >= 2000].copy()
    shibor_df = shibor_df.dropna(subset=["利率"])
    shibor_df["年月"] = shibor_df["报告日"].dt.strftime("%Y-%m")
    shibor_month_last = shibor_df.groupby("年月").tail(1).reset_index(drop=True)
    shibor_core = shibor_month_last[["年月", "利率"]].rename(columns={"利率": "Shibor"})
    
    start_date = "2000-01"
    end_date = datetime.now().strftime("%Y-%m")
    all_periods = pd.period_range(start=start_date, end=end_date, freq="M").astype(str)
    all_periods = pd.DataFrame({"年月": all_periods})
    
    return all_periods.merge(shibor_core, on="年月", how="left")

def get_cpi_data():
    """获取中国CPI数据"""
    cpi_yearly_df = ak.macro_china_cpi_yearly()
    cpi_yearly_df["日期"] = pd.to_datetime(cpi_yearly_df["日期"], errors="coerce")
    cpi_df = cpi_yearly_df[["日期", "今值"]].copy()
    cpi_df = cpi_df[cpi_df["日期"].dt.year >= 2000].copy()
    cpi_df = cpi_df.dropna(subset=["今值"])
    cpi_df["年月"] = cpi_df["日期"].dt.strftime("%Y-%m")
    cpi_monthly_last = cpi_df.groupby("年月").tail(1).reset_index(drop=True)
    cpi_final = cpi_monthly_last[["年月", "今值"]].rename(columns={"今值": "CPI"})
    
    start_date = "2000-01"
    end_date = datetime.now().strftime("%Y-%m")
    all_periods = pd.period_range(start=start_date, end=end_date, freq="M").astype(str)
    all_periods = pd.DataFrame({"年月": all_periods})
    
    return all_periods.merge(cpi_final, on="年月", how="left")

def get_china_bond_data():
    """获取10年期中国国债收益率数据"""
    START_YEAR = 2000
    TARGET_TERM = "中国国债收益率10年"
    
    bond_df = ak.bond_zh_us_rate(start_date="19901219")
    bond_df["日期"] = pd.to_datetime(bond_df["日期"], errors="coerce")
    bond_df = bond_df[
        (bond_df["日期"].dt.year >= START_YEAR) & 
        (bond_df[TARGET_TERM].notna())
    ].copy().reset_index(drop=True)
    
    bond_df["年月"] = bond_df["日期"].dt.strftime("%Y-%m")
    bond_month_end = bond_df.groupby("年月").tail(1).reset_index(drop=True)
    bond_core = bond_month_end[["年月", TARGET_TERM]].rename(columns={TARGET_TERM: "中债"})
    
    start_date = f"{START_YEAR}-01"
    end_date = datetime.now().strftime("%Y-%m")
    all_periods = pd.period_range(start=start_date, end=end_date, freq="M").astype(str)
    all_periods = pd.DataFrame({"年月": all_periods})
    
    return all_periods.merge(bond_core, on="年月", how="left")

if __name__ == "__main__":
    # 获取各指标数据
    print("正在获取各经济指标数据...")
    us_bond_df = get_us_bond_data()
    shibor_df = get_shibor_data()
    cpi_df = get_cpi_data()
    china_bond_df = get_china_bond_data()
    
    # 1. 生成多sheet的Excel
    multi_sheet_file = "经济指标数据_多sheet.xlsx"
    with pd.ExcelWriter(multi_sheet_file, engine="openpyxl") as writer:
        us_bond_df.to_excel(writer, sheet_name="10年期美债收益率", index=False)
        china_bond_df.to_excel(writer, sheet_name="10年期中国国债收益率", index=False)
        shibor_df.to_excel(writer, sheet_name="1年期Shibor", index=False)
        cpi_df.to_excel(writer, sheet_name="中国CPI", index=False)
    print(f"多sheet数据已保存至：{multi_sheet_file}")
    
    # 2. 生成单sheet的汇总Excel
    merged_df = us_bond_df.merge(china_bond_df, on="年月", how="left")
    merged_df = merged_df.merge(shibor_df, on="年月", how="left")
    merged_df = merged_df.merge(cpi_df, on="年月", how="left")
    
    single_sheet_file = "经济指标数据_汇总单sheet.xlsx"
    merged_df.to_excel(single_sheet_file, index=False)
    print(f"汇总单sheet数据已保存至：{single_sheet_file}")
    
    # 输出汇总信息
    print("\n汇总数据信息：")
    print(f"时间范围：{merged_df['年月'].min()} ~ {merged_df['年月'].max()}")
    print(f"总月数：{len(merged_df)}")
    print("各指标非空数据量：")
    for col in merged_df.columns[1:]:
        print(f"- {col}：{merged_df[col].notna().sum()}条")