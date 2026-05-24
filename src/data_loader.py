"""
数据加载模块（Data Loader）
负责读取药房在库台账、HIS 计费记录、医保上传记录三份数据
支持 CSV/Excel 双格式，处理日期格式归一化和字段名别名映射
"""

import pandas as pd
import warnings
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from datetime import datetime


class DataLoadWarning(UserWarning):
    """数据加载警告"""
    pass


class DataLoader:
    """数据加载器类

    负责加载三份数据：
    - 药房在库台账（pharmacy_stock）
    - HIS 计费记录（his_billing）
    - 医保上传记录（medical_upload）
    """

    # 必需字段定义
    REQUIRED_FIELDS = {
        'pharmacy_stock': ['药品编码', '规格', '批号', '在库数量', '有效期内'],
        'his_billing': ['药品编码', '规格', '计费时间', '计费数量', '患者ID'],
        'medical_upload': ['药品编码', '规格', '上传时间', '上传数量', '医保支付金额']
    }

    # 字段别名映射（支持多种常见命名）
    FIELD_ALIASES = {
        'pharmacy_stock': {
            '药品代码': '药品编码',
            '药物编码': '药品编码',
            '药品号': '药品编码',
            '规格型号': '规格',
            '批号': '批号',
            '批次号': '批号',
            '库存数量': '在库数量',
            '在库量': '在库数量',
            '库存量': '在库数量',
            '有效期': '有效期内',
            '到期日期': '有效期内',
        },
        'his_billing': {
            '药品代码': '药品编码',
            '药物编码': '药品编码',
            '药品号': '药品编码',
            '规格型号': '规格',
            '计费日期': '计费时间',
            '计费时刻': '计费时间',
            '费用时间': '计费时间',
            '计费数量': '计费数量',
            '收费数量': '计费数量',
            '患者ID': '患者ID',
            '患者编号': '患者ID',
            '病人ID': '患者ID',
        },
        'medical_upload': {
            '药品代码': '药品编码',
            '药物编码': '药品编码',
            '药品号': '药品编码',
            '规格型号': '规格',
            '上传日期': '上传时间',
            '上传时刻': '上传时间',
            '上传时间': '上传时间',
            '上传数量': '上传数量',
            '医保上传数量': '上传数量',
            '医保支付金额': '医保支付金额',
            '支付金额': '医保支付金额',
        }
    }

    def __init__(self, alias_mapping: Optional[Dict[str, Dict[str, str]]] = None, chunk_size: int = 10000):
        """初始化数据加载器

        Args:
            alias_mapping: 自定义字段别名映射，格式为 {data_type: {别名: 标准名}}
            chunk_size: 分块读取大小（默认 10000），用于大文件处理
        """
        self.alias_mapping = alias_mapping or {}
        self._load_stats = {}
        self.chunk_size = chunk_size

    def _apply_alias_mapping(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """应用字段别名映射

        Args:
            df: 原始 DataFrame
            data_type: 数据类型（pharmacy_stock/his_billing/medical_upload）

        Returns:
            列名标准化后的 DataFrame
        """
        # 合并默认别名和自定义别名
        combined_aliases = {}
        if data_type in self.FIELD_ALIASES:
            combined_aliases.update(self.FIELD_ALIASES[data_type])
        if data_type in self.alias_mapping:
            combined_aliases.update(self.alias_mapping[data_type])

        if not combined_aliases:
            return df

        # 重命名列
        rename_dict = {}
        for col in df.columns:
            if col in combined_aliases:
                rename_dict[col] = combined_aliases[col]

        if rename_dict:
            df = df.rename(columns=rename_dict)

        return df

    def _normalize_date_format(self, df: pd.DataFrame, date_columns: list) -> pd.DataFrame:
        """归一化日期格式

        自动识别并转换以下格式为 YYYY-MM-DD：
        - YYYY-MM-DD
        - YYYY/MM/DD
        - YYYYMMDD
        - YYYY.MM.DD

        Args:
            df: DataFrame
            date_columns: 日期列名列表

        Returns:
            日期格式归一化后的 DataFrame
        """
        for col in date_columns:
            if col not in df.columns:
                continue

            # 尝试转换为字符串处理
            df[col] = df[col].astype(str)

            # 替换常见分隔符
            df[col] = df[col].str.replace('/', '-')
            df[col] = df[col].str.replace('.', '-')

            # 处理 YYYYMMDD 格式（无分隔符）
            # 判断是否为 8 位数字
            mask = df[col].str.match(r'^\d{8}$')
            if mask.any():
                df.loc[mask, col] = pd.to_datetime(df.loc[mask, col], format='%Y%m%d').dt.strftime('%Y-%m-%d')

            # 尝试自动解析其他格式
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce')
                df[col] = df[col].dt.strftime('%Y-%m-%d')
            except Exception:
                pass

        return df

    def _validate_required_fields(self, df: pd.DataFrame, data_type: str) -> Tuple[bool, list]:
        """检查必需字段

        Args:
            df: DataFrame
            data_type: 数据类型

        Returns:
            (是否通过验证, 缺失字段列表)
        """
        required = self.REQUIRED_FIELDS.get(data_type, [])
        missing = [field for field in required if field not in df.columns]
        return len(missing) == 0, missing

    def _load_file(self, filepath: str, data_type: str, use_chunks: bool = False) -> pd.DataFrame:
        """加载单个文件

        Args:
            filepath: 文件路径
            data_type: 数据类型
            use_chunks: 是否使用分块读取（用于大文件）

        Returns:
            DataFrame（use_chunks=False）或分块迭代器（use_chunks=True）
        """
        filepath = Path(filepath)
        suffix = filepath.suffix.lower()

        # 根据扩展名选择读取方式
        if suffix in ['.csv']:
            try:
                if use_chunks:
                    return pd.read_csv(filepath, dtype=str, keep_default_na=False, chunksize=self.chunk_size)
                else:
                    df = pd.read_csv(filepath, dtype=str, keep_default_na=False)
            except pd.errors.EmptyDataError:
                # 空 CSV 文件，返回空 DataFrame
                df = pd.DataFrame()
        elif suffix in ['.xlsx', '.xls', '.xlsm']:
            try:
                df = pd.read_excel(filepath, dtype=str, keep_default_na=False)
            except pd.errors.EmptyDataError:
                df = pd.DataFrame()
        else:
            raise ValueError(f"不支持的文件格式: {suffix}，仅支持 CSV/Excel")

        # 应用字段别名映射
        df = self._apply_alias_mapping(df, data_type)

        return df

    def load_in_chunks(self, filepath: str, data_type: str):
        """分块加载文件（用于大文件处理）

        Args:
            filepath: 文件路径
            data_type: 数据类型

        Yields:
            分块 DataFrame
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        suffix = filepath.suffix.lower()
        if suffix not in ['.csv']:
            raise ValueError(f"分块读取仅支持 CSV 格式，当前格式: {suffix}")

        for chunk in pd.read_csv(filepath, dtype=str, keep_default_na=False, chunksize=self.chunk_size):
            chunk = self._apply_alias_mapping(chunk, data_type)
            yield chunk

    def load_pharmacy_stock(self, filepath: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """加载药房在库台账

        Args:
            filepath: 药房在库台账文件路径（CSV/Excel）

        Returns:
            (DataFrame, 加载报告)
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        df = self._load_file(str(filepath), 'pharmacy_stock')

        # 归一化日期字段
        date_cols = ['有效期内']
        df = self._normalize_date_format(df, date_cols)

        # 验证必需字段
        is_valid, missing = self._validate_required_fields(df, 'pharmacy_stock')
        if missing:
            msg = f"缺少必需字段: {missing}"
            warnings.warn(msg, DataLoadWarning)
            # 跳过缺失字段的记录
            df = df.dropna(subset=[f for f in self.REQUIRED_FIELDS['pharmacy_stock'] if f in df.columns])

        # 统计
        total = len(df)
        self._load_stats['pharmacy_stock'] = {
            'total': total,
            'valid': len(df),
            'skipped': total - len(df),
            'fields': list(df.columns)
        }

        # 加载报告
        report = {
            'filepath': str(filepath),
            'total_records': total,
            'valid_records': len(df),
            'skipped_records': total - len(df),
            'field_distribution': df['药品编码'].value_counts().head(10).to_dict() if '药品编码' in df.columns else {},
            'fields': list(df.columns)
        }

        return df, report

    def load_his_billing(self, filepath: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """加载 HIS 计费记录

        Args:
            filepath: HIS 计费记录文件路径（CSV/Excel）

        Returns:
            (DataFrame, 加载报告)
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        df = self._load_file(str(filepath), 'his_billing')

        # 归一化日期字段
        date_cols = ['计费时间']
        df = self._normalize_date_format(df, date_cols)

        # 验证必需字段
        is_valid, missing = self._validate_required_fields(df, 'his_billing')
        if missing:
            msg = f"缺少必需字段: {missing}"
            warnings.warn(msg, DataLoadWarning)
            df = df.dropna(subset=[f for f in self.REQUIRED_FIELDS['his_billing'] if f in df.columns])

        # 统计
        total = len(df)
        self._load_stats['his_billing'] = {
            'total': total,
            'valid': len(df),
            'skipped': total - len(df),
            'fields': list(df.columns)
        }

        report = {
            'filepath': str(filepath),
            'total_records': total,
            'valid_records': len(df),
            'skipped_records': total - len(df),
            'field_distribution': df['药品编码'].value_counts().head(10).to_dict() if '药品编码' in df.columns else {},
            'fields': list(df.columns)
        }

        return df, report

    def load_medical_upload(self, filepath: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """加载医保上传记录

        Args:
            filepath: 医保上传记录文件路径（CSV/Excel）

        Returns:
            (DataFrame, 加载报告)
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        df = self._load_file(str(filepath), 'medical_upload')

        # 归一化日期字段
        date_cols = ['上传时间']
        df = self._normalize_date_format(df, date_cols)

        # 验证必需字段
        is_valid, missing = self._validate_required_fields(df, 'medical_upload')
        if missing:
            msg = f"缺少必需字段: {missing}"
            warnings.warn(msg, DataLoadWarning)
            df = df.dropna(subset=[f for f in self.REQUIRED_FIELDS['medical_upload'] if f in df.columns])

        # 统计
        total = len(df)
        self._load_stats['medical_upload'] = {
            'total': total,
            'valid': len(df),
            'skipped': total - len(df),
            'fields': list(df.columns)
        }

        report = {
            'filepath': str(filepath),
            'total_records': total,
            'valid_records': len(df),
            'skipped_records': total - len(df),
            'field_distribution': df['药品编码'].value_counts().head(10).to_dict() if '药品编码' in df.columns else {},
            'fields': list(df.columns)
        }

        return df, report

    def get_load_summary(self) -> Dict[str, Dict[str, Any]]:
        """获取加载统计汇总

        Returns:
            各数据源加载统计
        """
        return self._load_stats

    def estimate_memory_usage(self, filepath: str) -> Dict[str, Any]:
        """估算文件内存占用

        Args:
            filepath: 文件路径

        Returns:
            估算信息（行数、预估内存MB）
        """
        import os
        filepath = Path(filepath)
        if not filepath.exists():
            return {'error': f'文件不存在: {filepath}'}

        file_size_mb = filepath.stat().st_size / (1024 * 1024)

        # 读取第一行获取列数
        try:
            first_chunk = pd.read_csv(filepath, dtype=str, keep_default_na=False, nrows=1)
            col_count = len(first_chunk.columns)
        except Exception:
            col_count = 0

        # 估算：每行约 500 字节
        try:
            line_count = sum(1 for _ in open(filepath, encoding='utf-8', errors='ignore')) - 1
        except Exception:
            line_count = 0

        estimated_memory_mb = (line_count * col_count * 500) / (1024 * 1024)

        return {
            'filepath': str(filepath),
            'file_size_mb': round(file_size_mb, 2),
            'line_count': line_count,
            'estimated_memory_mb': round(estimated_memory_mb, 2),
            'should_use_chunking': file_size_mb > 10  # 超过 10MB 建议分块
        }


def load_all_data(
    pharmacy_path: str,
    his_path: str,
    medical_path: str,
    alias_mapping: Optional[Dict[str, Dict[str, str]]] = None,
    chunk_size: int = 10000
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """便捷函数：加载三份数据

    Args:
        pharmacy_path: 药房在库台账路径
        his_path: HIS 计费记录路径
        medical_path: 医保上传记录路径
        alias_mapping: 自定义字段别名映射
        chunk_size: 分块读取大小

    Returns:
        (药房台账, HIS计费, 医保上传, 加载报告字典)
    """
    loader = DataLoader(alias_mapping, chunk_size=chunk_size)

    pharmacy_df, pharmacy_report = loader.load_pharmacy_stock(pharmacy_path)
    his_df, his_report = loader.load_his_billing(his_path)
    medical_df, medical_report = loader.load_medical_upload(medical_path)

    reports = {
        'pharmacy_stock': pharmacy_report,
        'his_billing': his_report,
        'medical_upload': medical_report
    }

    return pharmacy_df, his_df, medical_df, reports


if __name__ == '__main__':
    # 简单测试
    print("DataLoader 模块已加载")
    print("支持的数据类型: pharmacy_stock, his_billing, medical_upload")