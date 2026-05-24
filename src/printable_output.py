"""
可打印格式输出模块
将对账说明单转换为适合打印的格式
去除屏幕配色、添加页眉页脚、设置打印边距
支持 A4 纸打印
"""

import os
import re
from typing import Optional, List, Tuple
from datetime import datetime


class PrintableOutput:
    """
    可打印格式输出器
    将 HTML 对账说明单转换为适合打印的格式
    """

    def __init__(self, hospital_name: str = "XX医院"):
        """
        初始化可打印输出器

        Args:
            hospital_name: 医院名称（用于页眉）
        """
        self.hospital_name = hospital_name
        self.print_margin_cm = 2.0  # 打印边距 2cm

    def generate_printable(
        self,
        html_report_path: str,
        output_path: str,
        date_range: str = "",
        page_number: int = 1,
        total_pages: int = 1
    ) -> str:
        """
        生成可打印格式的 HTML

        Args:
            html_report_path: 原始 HTML 报告路径
            output_path: 输出文件路径
            date_range: 对账日期区间（用于页眉）
            page_number: 当前页码
            total_pages: 总页数

        Returns:
            生成的文件路径
        """
        # 读取原始 HTML
        with open(html_report_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # 转换为可打印格式
        printable_html = self._make_printable(
            html_content,
            date_range,
            page_number,
            total_pages
        )

        # 写入输出文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(printable_html)

        return output_path

    def _make_printable(
        self,
        html_content: str,
        date_range: str,
        page_number: int,
        total_pages: int
    ) -> str:
        """将 HTML 转换为可打印格式"""
        # 移除屏幕专用样式，添加打印友好样式
        print_styles = self._generate_print_styles()

        # 移除背景色和屏幕配色（黑白友好）
        html_content = self._remove_screen_colors(html_content)

        # 插入页眉页脚
        html_content = self._add_header_footer(
            html_content,
            date_range,
            page_number,
            total_pages
        )

        # 处理表格分页（避免一行被截断）
        html_content = self._handle_table_pagination(html_content)

        # 在 </head> 前插入打印样式
        html_content = html_content.replace(
            '</head>',
            print_styles + '\n</head>'
        )

        return html_content

    def _generate_print_styles(self) -> str:
        """生成打印样式"""
        margin_mm = int(self.print_margin_cm * 10)
        return f"""
    <style>
        @page {{
            size: A4;
            margin: {margin_mm}mm;
        }}
        * {{
            -webkit-print-color-adjust: exact !important;
            print-color-adjust: exact !important;
            color-adjust: exact !important;
        }}
        body {{
            font-family: "SimSun", "宋体", serif !important;
            font-size: 12px !important;
            color: #000 !important;
            background: #fff !important;
        }}
        .print-header {{
            position: fixed;
            top: -{margin_mm}mm;
            left: 0;
            right: 0;
            height: {margin_mm}mm;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #333;
            padding: 0 {margin_mm}mm;
            font-size: 10px;
            background: #fff;
        }}
        .print-footer {{
            position: fixed;
            bottom: -{margin_mm}mm;
            left: 0;
            right: 0;
            height: {margin_mm}mm;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-top: 1px solid #333;
            padding: 0 {margin_mm}mm;
            font-size: 10px;
            background: #fff;
        }}
        .container {{
            margin-top: {margin_mm}mm;
        }}
        table {{
            page-break-inside: auto !important;
            border-collapse: collapse !important;
        }}
        tr {{
            page-break-inside: avoid !important;
            page-break-after: auto !important;
        }}
        th, td {{
            border: 1px solid #333 !important;
            padding: 4px 6px !important;
            font-size: 11px !important;
        }}
        th {{
            background: #f0f0f0 !important;
        }}
        .no-print {{
            display: none !important;
        }}
        .anomaly-type-1 {{ color: #c00 !important; }}
        .anomaly-type-2 {{ color: #a00 !important; }}
        .anomaly-type-3 {{ color: #0066cc !important; }}
    </style>"""

    def _remove_screen_colors(self, html_content: str) -> str:
        """移除屏幕配色，使颜色在黑白打印时仍可区分"""
        # 将背景色改为白色
        html_content = re.sub(r'background:\s*#[a-fA-F0-9]+;?', 'background: #fff;', html_content)

        # 将浅色背景改为白色
        html_content = re.sub(r'background:#[a-fA-F0-9]{6}', 'background: #fff', html_content)

        # 保持文字颜色以便区分异常类型，但确保可读性
        # 异常类型已经是彩色文字，不需要修改

        return html_content

    def _add_header_footer(
        self,
        html_content: str,
        date_range: str,
        page_number: int,
        total_pages: int
    ) -> str:
        """添加页眉页脚"""
        header_html = f"""
        <div class="print-header">
            <span>{self.hospital_name} - 双通道药品对账说明单</span>
            <span>对账日期：{date_range or '本月'}</span>
        </div>
        """
        footer_html = f"""
        <div class="print-footer">
            <span>保密声明：本文件仅供内部使用，不得外传</span>
            <span>第 {page_number} / {total_pages} 页</span>
        </div>
        """
        # 在 body 开始后立即插入页眉
        html_content = html_content.replace('<body>', '<body>\n' + header_html)
        # 在 body 结束前插入页脚
        html_content = html_content.replace('</body>', footer_html + '\n</body>')

        return html_content

    def _handle_table_pagination(self, html_content: str) -> str:
        """处理表格分页，避免一行被截断"""
        # 为长表格添加保护样式
        table_protection = """
        <style>
            .section {{
                page-break-inside: avoid !important;
            }}
            .summary-grid {{
                page-break-inside: avoid !important;
            }}
            h1, h2, h3 {{
                page-break-after: avoid !important;
            }}
        </style>"""

        html_content = html_content.replace('</head>', table_protection + '\n</head>')
        return html_content

    def estimate_pages(self, html_report_path: str) -> int:
        """
        估算打印页数

        Args:
            html_report_path: HTML 报告路径

        Returns:
            估算的页数
        """
        with open(html_report_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 简单估算：统计表格行数
        row_count = content.count('<tr>')
        # 每页大约能容纳 30-40 行
        return max(1, (row_count - 10) // 35 + 1)


def generate_printable_report(
    html_report_path: str,
    output_path: str,
    hospital_name: str = "XX医院",
    date_range: str = ""
) -> str:
    """
    生成可打印报告的便捷函数

    Args:
        html_report_path: 原始 HTML 报告路径
        output_path: 输出文件路径
        hospital_name: 医院名称
        date_range: 对账日期区间

    Returns:
        生成的文件路径
    """
    output = PrintableOutput(hospital_name=hospital_name)

    # 估算总页数
    total_pages = output.estimate_pages(html_report_path)

    return output.generate_printable(
        html_report_path=html_report_path,
        output_path=output_path,
        date_range=date_range,
        page_number=1,
        total_pages=total_pages
    )


if __name__ == '__main__':
    print("PrintableOutput 模块已加载")
    print("可用函数: generate_printable_report()")