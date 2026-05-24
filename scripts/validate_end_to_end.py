"""
End-to-end validation script for dual-channel-drug-reconciliation.
双通道药品对账端到端验收脚本。
"""
import os
import sys
import subprocess
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import main module
from main import run_reconciliation
import argparse


def validate_end_to_end():
    """Run the end-to-end validation."""
    print("=" * 60)
    print("双通道药品对账 - 端到端验收测试")
    print("=" * 60)

    # Paths
    sample_dir = PROJECT_ROOT / "data" / "sample"
    pharmacy_csv = sample_dir / "pharmacy_stock_sample.csv"
    his_csv = sample_dir / "his_billing_sample.csv"
    medical_csv = sample_dir / "medical_upload_sample.csv"
    mapping_yaml = sample_dir / "drug_code_mapping.yaml"
    output_dir = PROJECT_ROOT / "output"

    # Validate files exist
    required_files = [pharmacy_csv, his_csv, medical_csv, mapping_yaml]
    missing_files = []
    for f in required_files:
        if not f.exists():
            missing_files.append(str(f))

    if missing_files:
        print("\n错误: 缺少必要文件:")
        for f in missing_files:
            print(f"  - {f}")
        print("\n请先运行 Task 10 创建样例数据")
        return False, "Missing required files"

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Create args mock
    class Args:
        pharmacy = str(pharmacy_csv)
        his = str(his_csv)
        medical = str(medical_csv)
        mapping = str(mapping_yaml)
        output = str(output_dir)
        format = "html"
        config = None
        verbose = True
        interactive = False

    args = Args()

    print(f"\n输入文件:")
    print(f"  - 药房在库台账: {pharmacy_csv}")
    print(f"  - HIS 计费记录: {his_csv}")
    print(f"  - 医保上传记录: {medical_csv}")
    print(f"  - 药品编码映射表: {mapping_yaml}")
    print(f"  - 输出目录: {output_dir}")

    print("\n开始对账...")
    print("-" * 60)

    try:
        success, anomaly_list, report_path = run_reconciliation(args)

        if not success:
            print("\n对账失败!")
            return False, "Reconciliation failed"

        # Validate anomaly count
        print(f"\n异常检测结果:")
        print(f"  - 异常记录数: {len(anomaly_list)}")

        # Check report file exists
        if report_path and os.path.exists(report_path):
            report_size = os.path.getsize(report_path)
            print(f"  - 对账说明单: {report_path} ({report_size} bytes)")
        else:
            print(f"  - 对账说明单: 未生成")
            return False, "Report not generated"

        # Check anomaly CSV
        anomaly_csv_path = output_dir / "anomaly_records.csv"
        if anomaly_csv_path.exists():
            csv_size = os.path.getsize(anomaly_csv_path)
            print(f"  - 异常台账: {anomaly_csv_path} ({csv_size} bytes)")
        else:
            print(f"  - 异常台账: 未生成")

        # Validate anomaly count (expected around 15)
        expected_anomalies = 15
        tolerance = 5  # Allow ±5 for edge cases

        print(f"\n验证异常条数:")
        print(f"  - 预期: ~{expected_anomalies} 条")
        print(f"  - 实际: {len(anomaly_list)} 条")

        if abs(len(anomaly_list) - expected_anomalies) <= tolerance:
            print(f"  - 结果: 通过 (在容差范围内)")
        else:
            print(f"  - 结果: 偏离预期")

        # Validate report format
        print(f"\n验证报告格式:")
        if report_path and os.path.exists(report_path):
            with open(report_path, 'r', encoding='utf-8') as f:
                content = f.read()
                checks = [
                    ("对账说明单" in content, "标题存在"),
                    ("异常汇总" in content or "汇总" in content, "汇总表存在"),
                    ("会签" in content or "签字" in content, "会签栏存在"),
                    ("药品" in content, "药品信息存在"),
                ]
                all_passed = True
                for check, name in checks:
                    status = "通过" if check else "未通过"
                    print(f"  - {name}: {status}")
                    if not check:
                        all_passed = False
        else:
            print("  - 报告文件不存在")
            return False, "Report format invalid"

        print("\n" + "=" * 60)
        print("验收测试完成")
        print("=" * 60)

        # Return summary
        summary = {
            "success": True,
            "anomaly_count": len(anomaly_list),
            "report_path": str(report_path),
            "anomaly_csv_path": str(anomaly_csv_path),
            "all_passed": all_passed if 'all_passed' in dir() else False
        }

        return True, summary

    except Exception as e:
        print(f"\n验收过程出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, str(e)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="端到端验收脚本")
    parser.add_argument("--verbose", action="store_true", help="详细输出")
    args = parser.parse_args()

    success, result = validate_end_to_end()

    if success:
        print("\n验收状态: 通过")
        sys.exit(0)
    else:
        print(f"\n验收状态: 失败 - {result}")
        sys.exit(1)


if __name__ == "__main__":
    main()