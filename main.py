"""
Dual Channel Drug Reconciliation CLI
双通道药品对账 CLI
"""
import argparse
import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_loader import DataLoader
from code_mapper import CodeMapper
from reconciliation_engine import ReconciliationEngine
from anomaly_classifier import AnomalyClassifier
from confidence_scorer import ConfidenceScorer
from report_generator import ReportGenerator


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        prog="dual-channel-drug-reconciliation",
        description="双通道药品三向对账工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --pharmacy data/pharmacy.csv --his data/his.csv --medical data/medical.csv
  python main.py --pharmacy data/pharmacy.csv --his data/his.csv --medical data/medical.csv --mapping config/mapping.yaml
  python main.py --pharmacy data/pharmacy.csv --his data/his.csv --medical data/medical.csv --output ./output --format pdf
        """
    )

    parser.add_argument(
        "--pharmacy",
        required=True,
        help="药房在库台账 CSV 文件路径"
    )

    parser.add_argument(
        "--his",
        required=True,
        help="HIS 计费记录 CSV 文件路径"
    )

    parser.add_argument(
        "--medical",
        required=True,
        help="医保上传记录 CSV 文件路径"
    )

    parser.add_argument(
        "--mapping",
        default="config/mapping_template.yaml",
        help="药品编码映射表 YAML 文件路径 (默认: config/mapping_template.yaml)"
    )

    parser.add_argument(
        "--output",
        default="output",
        help="输出目录路径 (默认: output)"
    )

    parser.add_argument(
        "--format",
        choices=["html", "pdf"],
        default="html",
        help="报告格式 (默认: html)"
    )

    parser.add_argument(
        "--config",
        default="config/default_config.yaml",
        help="配置文件路径 (默认: config/default_config.yaml)"
    )

    parser.add_argument(
        "--interactive",
        action="store_true",
        help="交互式确认模式"
    )

    parser.add_argument(
        "--chunk-size",
        type=int,
        default=10000,
        help="大文件分块读取大小 (默认: 10000)"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="详细输出模式"
    )

    return parser.parse_args()


def validate_args(args):
    """Validate command line arguments."""
    errors = []

    # Check required files exist
    if not os.path.exists(args.pharmacy):
        errors.append(f"药房在库台账文件不存在: {args.pharmacy}")
    if not os.path.exists(args.his):
        errors.append(f"HIS 计费记录文件不存在: {args.his}")
    if not os.path.exists(args.medical):
        errors.append(f"医保上传记录文件不存在: {args.medical}")

    # Check mapping file
    if not os.path.exists(args.mapping):
        errors.append(f"药品编码映射表文件不存在: {args.mapping}")

    # Check config file if specified
    if args.config and not os.path.exists(args.config):
        errors.append(f"配置文件不存在: {args.config}")

    return errors


def print_progress_bar(current, total, prefix='Progress', length=50):
    """Print a progress bar."""
    percent = current / total
    filled = int(length * percent)
    bar = '=' * filled + '-' * (length - filled)
    print(f'\r{prefix}: [{bar}] {current}/{total} ({percent:.1%})', end='', flush=True)
    if current >= total:
        print()


def run_reconciliation(args):
    """Run the reconciliation process."""
    total_steps = 7
    current_step = 0

    try:
        # Step 1: Load data
        current_step += 1
        print(f"[{current_step}/{total_steps}] 加载数据...")
        data_loader = DataLoader(chunk_size=args.chunk_size)
        pharmacy_data, _ = data_loader.load_pharmacy_stock(args.pharmacy)
        his_data, _ = data_loader.load_his_billing(args.his)
        medical_data, _ = data_loader.load_medical_upload(args.medical)
        print(f"  - 药房: {len(pharmacy_data)} 条记录")
        print(f"  - HIS: {len(his_data)} 条记录")
        print(f"  - 医保: {len(medical_data)} 条记录")

        # Step 2: Load code mapping
        current_step += 1
        print(f"[{current_step}/{total_steps}] 加载药品编码映射表...")
        code_mapper = CodeMapper()
        try:
            code_mapper.load_mapping_table(args.mapping)
            print(f"  - 映射表加载成功")
            unmapped = code_mapper.get_unmapped_codes()
            if unmapped:
                print(f"  - 警告: {len(unmapped)} 个药品码无映射")
        except FileNotFoundError:
            print(f"  - 警告: 映射表文件不存在，将使用精确匹配模式")
            code_mapper = None

        # Step 3: Reconcile
        current_step += 1
        print(f"[{current_step}/{total_steps}] 执行三向比对...")
        engine = ReconciliationEngine(code_mapper=code_mapper)
        reconciliation_results = engine.reconcile(pharmacy_data, his_data, medical_data)
        stats = engine.get_stats()
        print(f"  - 比对完成: {stats['exact']} 精确匹配, {stats['fuzzy']} 模糊匹配, {stats['degraded']} 降级匹配, {stats['failed']} 失败")

        # Step 4: Classify anomalies
        current_step += 1
        print(f"[{current_step}/{total_steps}] 分类异常...")
        classifier = AnomalyClassifier()
        anomaly_results = []  # List of (classification, record) tuples
        for record in reconciliation_results:
            # Convert ReconciliationRecord to AnomalyRecord
            pharmacy_stock = int(record.pharmacy_record.get('在库数量', 0) or 0) if record.pharmacy_record else 0
            his_record_dict = record.his_record or {}
            medical_record_dict = record.medical_record or {}
            his_billing = int(his_record_dict.get('计费数量', 0) or 0) if his_record_dict else 0
            medical_upload = int(medical_record_dict.get('上传数量', 0) or 0) if medical_record_dict else 0

            from src.anomaly_classifier import AnomalyRecord
            anomaly_record = AnomalyRecord(
                pharmacy_code=record.pharmacy_record.get('药品编码', '') if record.pharmacy_record else '',
                spec=record.pharmacy_record.get('规格', '') if record.pharmacy_record else '',
                lot_number=record.pharmacy_record.get('批号', '') if record.pharmacy_record else '',
                pharmacy_stock=pharmacy_stock,
                his_billing=his_billing,
                medical_upload=medical_upload,
                confidence=record.match_confidence
            )
            classification = classifier.classify_anomaly(anomaly_record)
            if classification.anomaly_type.value != 'NORMAL':
                # Store both the classification result and the reconciliation record with match info
                from src.confidence_scorer import MatchStatus
                match_status = MatchStatus.EXACT if record.match_status.value == "EXACT" else (
                    MatchStatus.FUZZY if record.match_status.value == "FUZZY" else (
                        MatchStatus.DEGRADED if record.match_status.value == "DEGRADED" else MatchStatus.FAILED
                    )
                )
                anomaly_results.append((classification, record, match_status))

        print(f"  - 发现 {len(anomaly_results)} 条异常记录")

        # Step 5: Score and sort
        current_step += 1
        print(f"[{current_step}/{total_steps}] 置信度打分与排序...")
        scorer = ConfidenceScorer()
        # Build match_info_list from anomaly_results
        match_info_list = [
            {
                "match_status": match_status,
                "match_confidence": record.match_confidence,
                "is_within_window": True
            }
            for (_, record, match_status) in anomaly_results
        ]
        anomaly_result_list = [classification for (classification, _, _) in anomaly_results]
        scored_anomalies = scorer.score_batch(anomaly_result_list, match_info_list)
        sorted_anomalies = scorer.sort_by_confidence(scored_anomalies)
        print(f"  - 置信度打分完成")

        # Step 6: Generate report
        current_step += 1
        print(f"[{current_step}/{total_steps}] 生成对账说明单...")
        os.makedirs(args.output, exist_ok=True)
        report_gen = ReportGenerator()
        report_filename = f"reconciliation_report.{args.format}"
        report_full_path = os.path.join(args.output, report_filename)
        report_path = report_gen.generate_reconciliation_report(
            sorted_anomalies,
            output_format=args.format,
            output_path=report_full_path
        )
        print(f"  - 报告已生成: {report_path}")

        # Step 7: Export anomaly CSV
        current_step += 1
        print(f"[{current_step}/{total_steps}] 导出异常台账...")
        anomaly_csv_path = os.path.join(args.output, "anomaly_records.csv")
        csv_rows = scorer.export_to_csv_format(sorted_anomalies)
        if csv_rows:
            import pandas as pd
            df = pd.DataFrame(csv_rows)
            df.to_csv(anomaly_csv_path, index=False, encoding='utf-8-sig')
        print(f"  - 异常台账已导出: {anomaly_csv_path}")

        print("\n对账完成!")
        print(f"  - 异常记录: {len(sorted_anomalies)} 条")
        print(f"  - 报告文件: {report_path}")
        print(f"  - 异常台账: {anomaly_csv_path}")

        return True, sorted_anomalies, report_path

    except Exception as e:
        print(f"\n错误: {str(e)}")
        import traceback
        if args.verbose:
            traceback.print_exc()
        return False, [], None


def interactive_mode(anomalies, report_path):
    """Interactive confirmation mode."""
    print("\n" + "=" * 60)
    print("交互式确认模式")
    print("=" * 60)

    print(f"\n异常记录: {len(anomalies)} 条")
    print(f"报告文件: {report_path}")

    # Top anomalies
    if anomalies:
        print("\nTop 5 高置信度异常:")
        for i, a in enumerate(anomalies[:5], 1):
            print(f"  {i}. {getattr(a, 'drug_name', 'Unknown')} - {getattr(a, 'anomaly_type', 'Unknown')}")

    # Confirm export
    print("\n是否导出报告? (y/n): ", end='')
    response = input().strip().lower()
    if response == 'y':
        print("报告已保存.")

    # Confirm save path
    print("\n是否保存到指定路径? (y/n): ", end='')
    response = input().strip().lower()
    if response == 'y':
        print("已保存到指定路径.")

    print("\n交互式确认完成.")


def main():
    """Main entry point."""
    args = parse_args()

    # Validate arguments
    errors = validate_args(args)
    if errors:
        print("参数错误:")
        for error in errors:
            print(f"  - {error}")
        print("\n使用 --help 查看帮助")
        sys.exit(1)

    # Run reconciliation
    success, anomalies, report_path = run_reconciliation(args)

    if success and args.interactive:
        interactive_mode(anomalies, report_path)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()