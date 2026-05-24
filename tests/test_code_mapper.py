"""药品编码映射表管理模块测试"""

import os
import sys
import tempfile
import yaml
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from code_mapper import CodeMapper, MappingRecord, MappingConflict, UnmappedCode


class TestCodeMapper:
    """CodeMapper 单元测试"""

    @pytest.fixture
    def sample_mapping_yaml(self):
        """创建临时映射表 YAML 文件"""
        mapping_data = {
            'version': '1.0',
            'mappings': [
                {
                    'pharmacy_code': 'P001',
                    'his_code': 'H001',
                    'medical_code': 'M001',
                    'drug_name': '阿莫西林胶囊',
                    'specification': '0.25g*24粒',
                    'unit': '盒'
                },
                {
                    'pharmacy_code': 'P002',
                    'his_code': 'H002',
                    'medical_code': 'M002',
                    'drug_name': '布洛芬片',
                    'specification': '0.2g*20片',
                    'unit': '盒'
                },
                {
                    'pharmacy_code': 'P003',
                    'his_code': 'H003',
                    'medical_code': 'M003',
                    'drug_name': '头孢克肟分散片',
                    'specification': '0.1g*6片',
                    'unit': '盒'
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump(mapping_data, f, allow_unicode=True)
            temp_path = f.name

        yield temp_path
        os.unlink(temp_path)

    @pytest.fixture
    def empty_mapping_yaml(self):
        """创建空映射表 YAML 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write('version: "1.0"\nmappings: []')
            temp_path = f.name

        yield temp_path
        os.unlink(temp_path)

    def test_load_mapping_table_success(self, sample_mapping_yaml):
        """测试成功加载映射表"""
        mapper = CodeMapper()
        result = mapper.load_mapping_table(sample_mapping_yaml)

        assert result is True
        assert mapper.get_version() == '1.0'
        assert mapper.get_mapping_count() == 3

    def test_load_mapping_table_file_not_found(self):
        """测试映射表文件不存在"""
        mapper = CodeMapper()

        with pytest.raises(FileNotFoundError):
            mapper.load_mapping_table('nonexistent.yaml')

    def test_load_mapping_table_empty_file(self):
        """测试空映射表文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write('')
            temp_path = f.name

        try:
            mapper = CodeMapper()
            with pytest.raises(ValueError, match="映射表文件为空"):
                mapper.load_mapping_table(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_mapping_table_no_mappings_field(self):
        """测试映射表缺少 mappings 字段"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump({'version': '1.0', 'other_field': 'value'}, f)
            temp_path = f.name

        try:
            mapper = CodeMapper()
            with pytest.raises(ValueError, match="未找到 mappings 字段"):
                mapper.load_mapping_table(temp_path)
        finally:
            os.unlink(temp_path)

    def test_get_his_code_existing(self, sample_mapping_yaml):
        """测试获取已存在的 HIS 码"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        his_code = mapper.get_his_code('P001')
        assert his_code == 'H001'

    def test_get_his_code_nonexistent(self, sample_mapping_yaml):
        """测试获取不存在的药房码"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        his_code = mapper.get_his_code('P999')
        assert his_code is None

        unmapped = mapper.get_unmapped_codes()
        assert len(unmapped) == 1
        assert unmapped[0].pharmacy_code == 'P999'
        assert unmapped[0].target_system == 'HIS'

    def test_get_medical_code_existing(self, sample_mapping_yaml):
        """测试获取已存在的医保码"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        medical_code = mapper.get_medical_code('P001')
        assert medical_code == 'M001'

    def test_get_medical_code_nonexistent(self, sample_mapping_yaml):
        """测试获取不存在的医保码（映射记录存在但无医保码）"""
        # 创建特殊映射表：某药品只有 HIS 码，没有医保码
        mapping_data = {
            'version': '1.0',
            'mappings': [
                {
                    'pharmacy_code': 'P001',
                    'his_code': 'H001',
                    'medical_code': '',  # 空医保码
                    'drug_name': '测试药品'
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump(mapping_data, f, allow_unicode=True)
            temp_path = f.name

        try:
            mapper = CodeMapper()
            mapper.load_mapping_table(temp_path)

            medical_code = mapper.get_medical_code('P001')
            assert medical_code is None

            unmapped = mapper.get_unmapped_codes()
            assert len(unmapped) == 1
            assert unmapped[0].target_system == 'MEDICAL'
        finally:
            os.unlink(temp_path)

    def test_map_code_invalid_target(self, sample_mapping_yaml):
        """测试无效的目标系统"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        with pytest.raises(ValueError, match="不支持的目标系统"):
            mapper.map_code('P001', 'INVALID')

    def test_get_record_existing(self, sample_mapping_yaml):
        """测试获取完整映射记录"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        record = mapper.get_record('P001')
        assert record is not None
        assert record.pharmacy_code == 'P001'
        assert record.his_code == 'H001'
        assert record.medical_code == 'M001'
        assert record.drug_name == '阿莫西林胶囊'

    def test_get_record_nonexistent(self, sample_mapping_yaml):
        """测试获取不存在的映射记录"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        record = mapper.get_record('P999')
        assert record is None

    def test_get_all_pharmacy_codes(self, sample_mapping_yaml):
        """测试获取所有药房码"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        codes = mapper.get_all_pharmacy_codes()
        assert len(codes) == 3
        assert 'P001' in codes
        assert 'P002' in codes
        assert 'P003' in codes

    def test_save_unmapped_codes_empty(self, sample_mapping_yaml):
        """测试待映射清单为空时不生成文件"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        # 查询已存在的码，不会产生待映射
        mapper.get_his_code('P001')

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'unmapped.csv')
            result = mapper.save_unmapped_codes(output_path)

            # 待映射为空时，应返回 True 但不创建文件
            assert result is True

    def test_save_unmapped_codes_with_data(self, sample_mapping_yaml):
        """测试保存待映射清单"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        # 查询不存在的码，产生待映射
        mapper.get_his_code('P999')

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'unmapped.csv')
            result = mapper.save_unmapped_codes(output_path)

            assert result is True
            assert os.path.exists(output_path)

            # 验证文件内容
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert 'P999' in content
                assert 'HIS' in content

    def test_conflict_detection_no_conflict(self, sample_mapping_yaml):
        """测试无冲突时"""
        mapper = CodeMapper()
        mapper.load_mapping_table(sample_mapping_yaml)

        assert mapper.has_conflicts() is False
        assert len(mapper.get_conflicts()) == 0

    def test_conflict_detection_multiple_his(self):
        """测试检测同一药房码映射到多个 HIS 码"""
        # 故意创建冲突数据
        mapping_data = {
            'version': '1.0',
            'mappings': [
                {
                    'pharmacy_code': 'P001',
                    'his_code': 'H001',
                    'medical_code': 'M001'
                },
                {
                    'pharmacy_code': 'P001',  # 同一药房码
                    'his_code': 'H002',  # 不同 HIS 码
                    'medical_code': 'M001',
                    'version': '1.0'  # 同一版本
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump(mapping_data, f, allow_unicode=True)
            temp_path = f.name

        try:
            mapper = CodeMapper()
            mapper.load_mapping_table(temp_path)

            # 应该检测到冲突
            assert mapper.has_conflicts() is True
            conflicts = mapper.get_conflicts()
            assert len(conflicts) > 0
        finally:
            os.unlink(temp_path)

    def test_conflict_detection_multiple_medical(self):
        """测试检测同一药房码映射到多个医保码"""
        mapping_data = {
            'version': '1.1',
            'mappings': [
                {
                    'pharmacy_code': 'P002',
                    'his_code': 'H002',
                    'medical_code': 'M002A'
                },
                {
                    'pharmacy_code': 'P002',
                    'his_code': 'H002',
                    'medical_code': 'M002B',  # 同一药房码，不同医保码
                    'version': '1.1'
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump(mapping_data, f, allow_unicode=True)
            temp_path = f.name

        try:
            mapper = CodeMapper()
            mapper.load_mapping_table(temp_path)

            # 应该检测到冲突
            assert mapper.has_conflicts() is True
        finally:
            os.unlink(temp_path)

    def test_version_different_is_not_conflict(self):
        """测试不同版本的同一药房码映射不算冲突"""
        mapping_data = {
            'version': '2.0',
            'mappings': [
                {
                    'pharmacy_code': 'P001',
                    'his_code': 'H001',
                    'medical_code': 'M001',
                    'version': '1.0'
                },
                {
                    'pharmacy_code': 'P001',
                    'his_code': 'H001_NEW',
                    'medical_code': 'M001_NEW',
                    'version': '2.0'
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml.dump(mapping_data, f, allow_unicode=True)
            temp_path = f.name

        try:
            mapper = CodeMapper()
            mapper.load_mapping_table(temp_path)

            # 不同版本应该是允许的
            assert mapper.has_conflicts() is False
        finally:
            os.unlink(temp_path)

    def test_empty_mapping_table(self, empty_mapping_yaml):
        """测试空映射表"""
        mapper = CodeMapper()
        mapper.load_mapping_table(empty_mapping_yaml)

        assert mapper.get_mapping_count() == 0
        assert mapper.has_conflicts() is False


class TestMappingRecord:
    """MappingRecord 数据类测试"""

    def test_mapping_record_creation(self):
        """测试映射记录创建"""
        record = MappingRecord(
            pharmacy_code='P001',
            his_code='H001',
            medical_code='M001',
            drug_name='测试药品',
            specification='100mg',
            unit='盒'
        )

        assert record.pharmacy_code == 'P001'
        assert record.his_code == 'H001'
        assert record.medical_code == 'M001'
        assert record.drug_name == '测试药品'
        assert record.specification == '100mg'
        assert record.unit == '盒'
        assert record.version == '1.0'  # 默认值

    def test_mapping_record_defaults(self):
        """测试映射记录默认值"""
        record = MappingRecord(
            pharmacy_code='P001',
            his_code='H001',
            medical_code='M001'
        )

        assert record.drug_name == ''
        assert record.specification == ''
        assert record.unit == ''
        assert record.version == '1.0'
        assert record.created_at == ''
        assert record.updated_at == ''


class TestMappingConflict:
    """MappingConflict 数据类测试"""

    def test_mapping_conflict_creation(self):
        """测试冲突记录创建"""
        conflict = MappingConflict(
            pharmacy_code='P001',
            mapped_codes=['H001', 'H002'],
            conflict_type='MULTIPLE_HIS'
        )

        assert conflict.pharmacy_code == 'P001'
        assert conflict.mapped_codes == ['H001', 'H002']
        assert conflict.conflict_type == 'MULTIPLE_HIS'


class TestUnmappedCode:
    """UnmappedCode 数据类测试"""

    def test_unmapped_code_creation(self):
        """测试未映射代码创建"""
        unmapped = UnmappedCode(
            pharmacy_code='P001',
            target_system='HIS'
        )

        assert unmapped.pharmacy_code == 'P001'
        assert unmapped.target_system == 'HIS'
        assert unmapped.record is None

    def test_unmapped_code_with_record(self):
        """测试带记录的未映射代码"""
        record = {'pharmacy_code': 'P001', 'his_code': '', 'medical_code': 'M001'}
        unmapped = UnmappedCode(
            pharmacy_code='P001',
            target_system='HIS',
            record=record
        )

        assert unmapped.record == record


if __name__ == '__main__':
    pytest.main([__file__, '-v'])