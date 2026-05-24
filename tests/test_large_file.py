"""
大文件处理测试
验证 DataLoader 分块读取功能
"""
import pytest
import pandas as pd
import tempfile
import os
from pathlib import Path
from src.data_loader import DataLoader


class TestLargeFileProcessing:
    """大文件处理测试"""

    def test_chunked_reading_pharmacy_stock(self):
        """测试分块读取药房在库数据"""
        # 创建大量测试数据
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # 写入 15000 条记录（超过默认 chunk_size=10000）
            f.write("药品编码,规格,批号,在库数量,有效期内\n")
            for i in range(15000):
                f.write(f"P{i:05d},规格{i%10},LOT{i%100},{100+i%50},2025-12-31\n")
            temp_path = f.name

        try:
            loader = DataLoader(chunk_size=5000)
            chunks = list(loader.load_in_chunks(temp_path, 'pharmacy_stock'))

            # 应该至少有 3 个分块（15000 / 5000 = 3）
            assert len(chunks) >= 3, f"期望至少 3 个分块，实际得到 {len(chunks)} 个"

            # 验证每块都是 DataFrame
            for chunk in chunks:
                assert isinstance(chunk, pd.DataFrame)
                assert len(chunk) <= 5000  # 不超过 chunk_size

            # 验证总记录数
            total_records = sum(len(chunk) for chunk in chunks)
            assert total_records == 15000, f"期望 15000 条记录，实际得到 {total_records} 条"

        finally:
            os.unlink(temp_path)

    def test_chunked_reading_his_billing(self):
        """测试分块读取 HIS 计费数据"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,规格,计费时间,计费数量,患者ID\n")
            for i in range(12000):
                f.write(f"H{i:05d},规格{i%10},2025-01-{i%28+1:02d},{50+i%100},P{i:05d}\n")
            temp_path = f.name

        try:
            loader = DataLoader(chunk_size=4000)
            chunks = list(loader.load_in_chunks(temp_path, 'his_billing'))

            assert len(chunks) >= 3, f"期望至少 3 个分块，实际得到 {len(chunks)} 个"

            total_records = sum(len(chunk) for chunk in chunks)
            assert total_records == 12000

        finally:
            os.unlink(temp_path)

    def test_chunked_reading_medical_upload(self):
        """测试分块读取医保上传数据"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,规格,上传时间,上传数量,医保支付金额\n")
            for i in range(10000):
                f.write(f"M{i:05d},规格{i%10},2025-01-{i%28+1:02d},{30+i%50},{1000.50+i%200}\n")
            temp_path = f.name

        try:
            loader = DataLoader(chunk_size=3000)
            chunks = list(loader.load_in_chunks(temp_path, 'medical_upload'))

            assert len(chunks) >= 3

            total_records = sum(len(chunk) for chunk in chunks)
            assert total_records == 10000

        finally:
            os.unlink(temp_path)

    def test_estimate_memory_usage(self):
        """测试内存占用估算"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,规格,批号,在库数量,有效期内\n")
            for i in range(1000):
                f.write(f"P{i:05d},规格{i%10},LOT{i%100},{100+i%50},2025-12-31\n")
            temp_path = f.name

        try:
            loader = DataLoader()
            result = loader.estimate_memory_usage(temp_path)

            assert 'file_size_mb' in result
            assert 'line_count' in result
            assert 'estimated_memory_mb' in result
            assert 'should_use_chunking' in result
            assert result['line_count'] == 1000  # 1000 data lines (header excluded by count)

        finally:
            os.unlink(temp_path)

    def test_non_csv_chunk_error(self):
        """测试非 CSV 文件分块读取报错"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            loader = DataLoader()
            with pytest.raises(ValueError, match="分块读取仅支持 CSV 格式"):
                list(loader.load_in_chunks(temp_path, 'pharmacy_stock'))

        finally:
            os.unlink(temp_path)

    def test_large_file_with_small_chunk(self):
        """测试小分块处理大文件（验证内存不溢出）"""
        # 创建 50000 条记录
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,规格,批号,在库数量,有效期内\n")
            for i in range(50000):
                f.write(f"P{i:05d},规格{i%10},LOT{i%100},{100+i%50},2025-12-31\n")
            temp_path = f.name

        try:
            # 使用 5000 的 chunk_size，需要 10 次迭代
            loader = DataLoader(chunk_size=5000)
            chunks = list(loader.load_in_chunks(temp_path, 'pharmacy_stock'))

            assert len(chunks) == 10, f"期望 10 个分块，实际得到 {len(chunks)} 个"

            total_records = sum(len(chunk) for chunk in chunks)
            assert total_records == 50000

        finally:
            os.unlink(temp_path)

    def test_chunked_reading_with_alias_mapping(self):
        """测试分块读取时字段别名映射仍然有效"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # 使用别名列名
            f.write("药品代码,规格型号,批次号,库存数量,到期日期\n")
            for i in range(5000):
                f.write(f"P{i:05d},规格{i%10},LOT{i%100},{100+i%50},2025-12-31\n")
            temp_path = f.name

        try:
            loader = DataLoader(chunk_size=2000)
            chunks = list(loader.load_in_chunks(temp_path, 'pharmacy_stock'))

            assert len(chunks) >= 3

            # 验证别名已被映射
            first_chunk = chunks[0]
            assert '药品编码' in first_chunk.columns
            assert '规格' in first_chunk.columns
            assert '批号' in first_chunk.columns
            assert '在库数量' in first_chunk.columns
            assert '有效期内' in first_chunk.columns

            # 确认原来的别名不在
            assert '药品代码' not in first_chunk.columns
            assert '批次号' not in first_chunk.columns

        finally:
            os.unlink(temp_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])