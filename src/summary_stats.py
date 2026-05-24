"""
Summary Statistics Module
异常汇总统计模块 - 对异常台账做汇总统计
"""
from typing import List, Dict, Any, Optional
from collections import defaultdict
from dataclasses import dataclass


@dataclass
class AnomalyGroup:
    """异常分组"""
    group_key: str
    group_label: str
    count: int
    percentage: float
    avg_confidence: float
    items: List[Dict[str, Any]]


class SummaryStats:
    """
    异常汇总统计器
    对异常台账做汇总统计（按药品类型/科室/时间段分布）
    输出统计报表 CSV/HTML；支持科主任查阅的科室维度视图
    """

    def __init__(self):
        """初始化统计器"""
        pass

    def generate_summary(
        self,
        anomaly_list: List[Dict[str, Any]],
        group_by: str = "drug_type"
    ) -> List[AnomalyGroup]:
        """
        生成分组汇总统计

        Args:
            anomaly_list: 异常记录列表
            group_by: 分组维度（drug_type/anomaly_type/time_period）

        Returns:
            List[AnomalyGroup]: 分组统计结果
        """
        if not anomaly_list:
            return []

        # 按维度分组
        groups = defaultdict(list)
        for item in anomaly_list:
            key = self._get_group_key(item, group_by)
            groups[key].append(item)

        # 计算每个分组的统计
        total = len(anomaly_list)
        results = []

        for key, items in groups.items():
            avg_confidence = sum(
                item.get("confidence_score", item.get("confidence", 0))
                for item in items
            ) / len(items) if items else 0

            group = AnomalyGroup(
                group_key=key,
                group_label=self._get_group_label(key, group_by),
                count=len(items),
                percentage=len(items) / total * 100 if total > 0 else 0,
                avg_confidence=round(avg_confidence, 3),
                items=items
            )
            results.append(group)

        # 按数量降序排序
        results.sort(key=lambda x: x.count, reverse=True)

        return results

    def _get_group_key(self, item: Dict[str, Any], group_by: str) -> str:
        """获取分组键"""
        if group_by == "drug_type":
            # 按药品类型（从规格推断）
            spec = item.get("规格") or item.get("specification", "")
            if "mg" in spec.lower():
                return "西药"
            elif "中" in spec:
                return "中成药"
            else:
                return "其他"

        elif group_by == "anomaly_type":
            # 按异常类型
            anomaly_type = item.get("anomaly_type") or item.get("类型", "UNKNOWN")
            return anomaly_type

        elif group_by == "time_period":
            # 按时间段（月份）
            billing_time = item.get("计费时间") or item.get("billing_time", "")
            if billing_time:
                # 提取年月
                if isinstance(billing_time, str) and len(billing_time) >= 7:
                    return billing_time[:7]  # YYYY-MM
            return "未知时间段"

        else:
            return "UNKNOWN"

    def _get_group_label(self, key: str, group_by: str) -> str:
        """获取分组标签"""
        return key  # 可以扩展为更友好的显示标签

    def export_to_csv(
        self,
        anomaly_list: List[Dict[str, Any]],
        group_by: str,
        output_path: str
    ) -> None:
        """
        导出分组统计为 CSV

        Args:
            anomaly_list: 异常记录列表
            group_by: 分组维度
            output_path: 输出文件路径
        """
        import csv

        groups = self.generate_summary(anomaly_list, group_by)

        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["分组", "标签", "数量", "占比(%)", "平均置信度"])

            for group in groups:
                writer.writerow([
                    group.group_key,
                    group.group_label,
                    group.count,
                    round(group.percentage, 2),
                    group.avg_confidence
                ])

    def generate_department_view(
        self,
        anomaly_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成科室维度视图（方便科主任查阅）

        Args:
            anomaly_list: 异常记录列表

        Returns:
            Dict: 科室维度统计数据
        """
        # 按药品编码分组（假设同一药品属于同一科室）
        dept_groups = defaultdict(lambda: {
            "total": 0,
            "by_type": defaultdict(int),
            "avg_confidence": 0,
            "items": []
        })

        for item in anomaly_list:
            drug_code = item.get("药品编码", "UNKNOWN")
            dept_groups[drug_code]["total"] += 1
            dept_groups[drug_code]["items"].append(item)

            anomaly_type = item.get("anomaly_type", "UNKNOWN")
            dept_groups[drug_code]["by_type"][anomaly_type] += 1

        # 计算平均置信度
        for dept, data in dept_groups.items():
            if data["items"]:
                data["avg_confidence"] = sum(
                    item.get("confidence_score", 0) for item in data["items"]
                ) / len(data["items"])

        return {
            "departments": dept_groups,
            "total_anomalies": len(anomaly_list),
            "total_departments": len(dept_groups)
        }

    def generate_html_report(
        self,
        anomaly_list: List[Dict[str, Any]],
        output_path: str,
        group_by: str = "anomaly_type"
    ) -> None:
        """
        生成 HTML 统计报告

        Args:
            anomaly_list: 异常记录列表
            output_path: 输出文件路径
            group_by: 分组维度
        """
        groups = self.generate_summary(anomaly_list, group_by)

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>异常汇总统计报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
        .percentage {{ color: #666; }}
    </style>
</head>
<body>
    <h1>异常汇总统计报告</h1>
    <p>总计异常: {len(anomaly_list)} 条</p>
    <p>分组维度: {group_by}</p>

    <h2>分组统计</h2>
    <table>
        <tr>
            <th>分组</th>
            <th>数量</th>
            <th>占比</th>
            <th>平均置信度</th>
        </tr>
"""

        for group in groups:
            html += f"""
        <tr>
            <td>{group.group_label}</td>
            <td>{group.count}</td>
            <td class="percentage">{group.percentage:.1f}%</td>
            <td>{group.avg_confidence:.3f}</td>
        </tr>
"""

        html += """
    </table>
</body>
</html>
"""

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

    def get_top_anomalies(
        self,
        anomaly_list: List[Dict[str, Any]],
        by_confidence: bool = True,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取最严重的异常（按置信度或数量）

        Args:
            anomaly_list: 异常记录列表
            by_confidence: True=按置信度，False=按数量
            limit: 返回数量

        Returns:
            List[Dict]: Top N 异常
        """
        if by_confidence:
            sorted_list = sorted(
                anomaly_list,
                key=lambda x: x.get("confidence_score", x.get("confidence", 0)),
                reverse=True
            )
        else:
            sorted_list = sorted(
                anomaly_list,
                key=lambda x: x.get("count", x.get("数量", 0)),
                reverse=True
            )

        return sorted_list[:limit]