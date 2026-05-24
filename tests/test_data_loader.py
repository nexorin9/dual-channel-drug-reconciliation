"""
数据加载模块单元测试
覆盖正常/异常/边缘输入场景
"""

import pytest
import pandas as pd
import tempfile
import os
from pathlib import Path
from src.data_loader import DataLoader, load_all_data, DataLoadWarning


class TestDataLoader:
    """DataLoader 单元测试"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_pharmacy_csv(self, temp_dir):
        """创建药房在库台账样例 CSV"""
        csv_content = """药品编码,规格,批号,在库数量,有效期内
P001,10mg*14片,批号A001,100,2026-12-31
P002,20mg*10片,批号A002,50,2026-11-30
P003,50mg*10片,批号A003,200,2026-10-15
"""
        filepath = temp_dir / "pharmacy_stock.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    @pytest.fixture
    def sample_his_csv(self, temp_dir):
        """创建 HIS 计费记录样例 CSV"""
        csv_content = """药品编码,规格,计费时间,计费数量,患者ID
P001,10mg*14片,2026-05-20,10,患者001
P002,20mg*10片,2026-05-21,5,患者002
P004,30mg*10片,2026-05-22,20,患者003
"""
        filepath = temp_dir / "his_billing.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    @pytest.fixture
    def sample_medical_csv(self, temp_dir):
        """创建医保上传记录样例 CSV"""
        csv_content = """药品编码,规格,上传时间,上传数量,医保支付金额
P001,10mg*14片,2026-05-20,10,80.00
P002,20mg*10片,2026-05-21,5,120.00
"""
        filepath = temp_dir / "medical_upload.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    @pytest.fixture
    def pharmacy_with_alias_csv(self, temp_dir):
        """创建带字段别名的药房台账 CSV"""
        csv_content = """药品代码,规格型号,批次号,库存数量,有效期
P001,10mg*14片,批号A001,100,2026-12-31
P002,20mg*10片,批号A002,50,2026-11-30
"""
        filepath = temp_dir / "pharmacy_alias.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    @pytest.fixture
    def pharmacy_with_missing_fields_csv(self, temp_dir):
        """创建缺少必需字段的药房台账 CSV"""
        csv_content = """药品编码,规格,批号
P001,10mg*14片,批号A001
P002,20mg*10片,批号A002
"""
        filepath = temp_dir / "pharmacy_missing.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    @pytest.fixture
    def pharmacy_date_formats_csv(self, temp_dir):
        """创建多种日期格式的药房台账 CSV"""
        csv_content = """药品编码,规格,批号,在库数量,有效期内
P001,10mg*14片,批号A001,100,2026-12-31
P002,20mg*10片,批号A002,50,2026/11/30
P003,50mg*10片,批号A003,200,2026.10.15
P004,30mg*10片,批号A004,150,20261015
"""
        filepath = temp_dir / "pharmacy_dates.csv"
        filepath.write_text(csv_content, encoding='utf-8')
        return str(filepath)

    def test_load_pharmacy_stock_normal(self, sample_pharmacy_csv):
        """测试：正常加载药房在库台账"""
        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(sample_pharmacy_csv)

        assert len(df) == 3
        assert '药品编码' in df.columns
        assert '在库数量' in df.columns
        assert report['total_records'] == 3
        assert report['valid_records'] == 3
        assert report['skipped_records'] == 0

    def test_load_pharmacy_stock_with_alias(self, pharmacy_with_alias_csv):
        """测试：带字段别名映射的药房台账"""
        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(pharmacy_with_alias_csv)

        # 别名应被映射为标准字段名
        assert '药品编码' in df.columns
        assert '规格' in df.columns
        assert '批号' in df.columns
        assert '在库数量' in df.columns
        assert '有效期内' in df.columns

    def test_load_pharmacy_stock_missing_fields(self, pharmacy_with_missing_fields_csv):
        """测试：缺少必需字段时跳过记录并警告"""
        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(pharmacy_with_missing_fields_csv)

        # 缺少字段时应跳过记录
        assert len(df) == 0 or '在库数量' not in df.columns or '有效期内' not in df.columns

    def test_load_his_billing_normal(self, sample_his_csv):
        """测试：正常加载 HIS 计费记录"""
        loader = DataLoader()
        df, report = loader.load_his_billing(sample_his_csv)

        assert len(df) == 3
        assert '药品编码' in df.columns
        assert '计费时间' in df.columns
        assert report['total_records'] == 3

    def test_load_medical_upload_normal(self, sample_medical_csv):
        """测试：正常加载医保上传记录"""
        loader = DataLoader()
        df, report = loader.load_medical_upload(sample_medical_csv)

        assert len(df) == 2
        assert '药品编码' in df.columns
        assert '医保支付金额' in df.columns

    def test_date_format_normalization(self, pharmacy_date_formats_csv):
        """测试：日期格式归一化"""
        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(pharmacy_date_formats_csv)

        # 所有日期应归一化为 YYYY-MM-DD 格式
        assert df['有效期内'].str.match(r'^\d{4}-\d{2}-\d{2}$').all()

    def test_file_not_found(self):
        """测试：文件不存在时抛出 FileNotFoundError"""
        loader = DataLoader()
        with pytest.raises(FileNotFoundError):
            loader.load_pharmacy_stock("nonexistent_file.csv")

    def test_load_summary(self, sample_pharmacy_csv, sample_his_csv, sample_medical_csv):
        """测试：获取加载统计汇总"""
        loader = DataLoader()
        loader.load_pharmacy_stock(sample_pharmacy_csv)
        loader.load_his_billing(sample_his_csv)
        loader.load_medical_upload(sample_medical_csv)

        summary = loader.get_load_summary()

        assert 'pharmacy_stock' in summary
        assert 'his_billing' in summary
        assert 'medical_upload' in summary
        assert summary['pharmacy_stock']['total'] == 3

    def test_load_all_data_convenience_function(self, sample_pharmacy_csv, sample_his_csv, sample_medical_csv):
        """测试：load_all_data 便捷函数"""
        pharmacy_df, his_df, medical_df, reports = load_all_data(
            sample_pharmacy_csv,
            sample_his_csv,
            sample_medical_csv
        )

        assert len(pharmacy_df) == 3
        assert len(his_df) == 3
        assert len(medical_df) == 2
        assert 'pharmacy_stock' in reports
        assert 'his_billing' in reports
        assert 'medical_upload' in reports

    def test_excel_format_support(self, temp_dir):
        """测试：Excel 格式支持（如果 xlsxwriter 可用）"""
        try:
            import xlsxwriter
        except ImportError:
            pytest.skip("xlsxwriter 未安装，跳过 Excel 测试")

        # 创建 Excel 文件
        excel_path = temp_dir / "test_pharmacy.xlsx"
        df = pd.DataFrame({
            '药品编码': ['P001', 'P002'],
            '规格': ['10mg*14片', '20mg*10片'],
            '批号': ['批号A001', '批号A002'],
            '在库数量': [100, 50],
            '有效期内': ['2026-12-31', '2026-11-30']
        })
        df.to_excel(excel_path, index=False, engine='xlsxwriter')

        loader = DataLoader()
        loaded_df, report = loader.load_pharmacy_stock(str(excel_path))

        assert len(loaded_df) == 2
        assert '药品编码' in loaded_df.columns


class TestDataLoaderEdgeCases:
    """边缘情况测试"""

    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_empty_csv(self, temp_dir):
        """测试：空 CSV 文件"""
        csv_path = temp_dir / "empty.csv"
        csv_path.write_text("", encoding='utf-8')

        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(str(csv_path))

        assert len(df) == 0

    def test_csv_with_empty_rows(self, temp_dir):
        """测试：带空行的 CSV"""
        csv_content = """药品编码,规格,批号,在库数量,有效期内
P001,10mg*14片,批号A001,100,2026-12-31

P002,20mg*10片,批号A002,50,2026-11-30
"""
        csv_path = temp_dir / "empty_rows.csv"
        csv_path.write_text(csv_content, encoding='utf-8')

        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(str(csv_path))

        # pandas 会自动跳过空行
        assert len(df) >= 2

    def test_special_characters_in_data(self, temp_dir):
        """测试：数据中含特殊字符"""
        csv_content = """药品编码,规格,批号,在库数量,有效期内
P001,10mg*14片（含说明书）,批号A001,100,2026-12-31
P002,20mg/10片,批号A002,50,2026-11-30
"""
        csv_path = temp_dir / "special_chars.csv"
        csv_path.write_text(csv_content, encoding='utf-8')

        loader = DataLoader()
        df, report = loader.load_pharmacy_stock(str(csv_path))

        assert len(df) == 2

    def test_custom_alias_mapping(self, temp_dir):
        """测试：自定义字段别名映射"""
        csv_content = """药品代码,规格型号,批次号,库存数量,有效期
P001,10mg*14片,批号A001,100,2026-12-31
"""
        csv_path = temp_dir / "custom_alias.csv"
        csv_path.write_text(csv_content, encoding='utf-8')

        # 自定义别名映射
        custom_alias = {
            'pharmacy_stock': {
                '药品代码': '药品编码',
                '规格型号': '规格',
                '批次号': '批号',
                '库存数量': '在库数量',
                '有效期': '有效期内'
            }
        }

        loader = DataLoader(alias_mapping=custom_alias)
        df, report = loader.load_pharmacy_stock(str(csv_path))

        assert '药品编码' in df.columns
        assert '规格' in df.columns


if __name__ == '__main__':
    pytest.main([__file__, '-v'])