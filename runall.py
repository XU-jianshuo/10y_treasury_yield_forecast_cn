# -*- coding: utf-8 -*-
"""
全自动运行资产配置预测全流程（6个脚本）
顺序：
1. akshare数据提取.py          → 获取原始数据
2. 国家数据汇总.py              → 构建国际数据库
3. 国家历史对照预测利率.py      → 生成历史对标路径
4. 情景假设下利率预测.py        → 结构性情景预测
5. 时间序列预测.py              → 计量模型外推
6. 预测汇总.py                  → 汇总六种方法结果
"""

import subprocess
import sys
import os

# 使用当前 Python 环境
python_exec = sys.executable

# 定义完整执行序列（严格按依赖顺序）
scripts_in_order = [
    "akshare数据提取.py",
    "国家数据汇总.py",
    "国家历史对照预测利率.py",
    "情景假设下利率预测.py",
    "时间序列预测.py",
    "预测汇总.py"
]

def run_script(script_name):
    print(f"\n🚀 正在运行: {script_name}")
    print("=" * 60)
    if not os.path.exists(script_name):
        print(f"⚠️  跳过：{script_name} 不存在")
        return True  # 不视为错误，允许缺失（但通常不应缺失）
    
    try:
        result = subprocess.run(
            [python_exec, script_name],
            check=True,
            text=True,
            capture_output=False  # 实时显示输出
        )
        print(f"✅ {script_name} 运行成功！\n")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {script_name} 运行失败！退出代码: {e.returncode}")
        if e.stderr:
            print("错误详情:")
            print(e.stderr[-1000:])  # 打印最后1000字符
        return False
    except Exception as e:
        print(f"💥 意外错误: {e}")
        return False

def main():
    print("🎯 开始全自动资产配置预测流程（共6步）")
    print("环境: ", python_exec)
    print("-" * 60)

    for i, script in enumerate(scripts_in_order, 1):
        print(f"\n📌 第 {i}/6 步")
        success = run_script(script)
        if not success:
            print(f"\n🛑 流程在第 {i} 步中断。请修复后重试。")
            sys.exit(1)
    
    print("\n🎉 全流程成功完成！")
    print("\n📁 关键输出文件清单：")
    print("  • 经济指标数据_汇总单sheet.xlsx")
    print("  • output_yield_monthly.csv")
    print("  • simulated_china_paths_2015_2045.csv")
    print("  • CN_10Y_Forecast_2026-2034.xlsx")
    print("  • CN_10Y_VAR_GARCH_Forecast.xlsx")
    print("  • forecast_summary_2026_2034.xlsx")
    print("\n📊 图像文件：")
    print("  • four_countries_macro_comparison.png")
    print("  • china_interest_rate_2000_2045_comparison.png")
    print("  • CN_10Y_Forecast_Chart.png")
    print("  • CN_10Y_VAR_GARCH_Forecast.png")

if __name__ == "__main__":
    main()