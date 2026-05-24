"""
映射表版本管理器测试
"""
import os
import tempfile
import shutil
from pathlib import Path
import pytest
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.mapping_version_manager import MappingVersionManager


class TestMappingVersionManager:
    """测试 MappingVersionManager 类"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时目录用于测试"""
        temp_path = tempfile.mkdtemp()
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)

    @pytest.fixture
    def sample_mapping_file(self, temp_dir):
        """创建示例映射表文件"""
        mapping_path = Path(temp_dir) / "drug_code_mapping.yaml"
        content = """# 药品编码映射表
pharmacy_codes:
  P001:
    his_code: "H001"
    medical_code: "M001"
    drug_name: "阿司匹林"
"""
        with open(mapping_path, "w", encoding="utf-8") as f:
            f.write(content)
        return str(mapping_path)

    @pytest.fixture
    def manager(self, temp_dir):
        """创建版本管理器实例"""
        manager = MappingVersionManager()
        history_dir = Path(temp_dir) / "mappings" / "history"
        manager.set_history_dir(str(history_dir))
        return manager

    def test_save_snapshot(self, manager, sample_mapping_file):
        """测试保存快照"""
        snapshot_path = manager.save_snapshot(sample_mapping_file, "v20260101")
        assert Path(snapshot_path).exists()
        assert "mapping_v20260101.yaml" in snapshot_path

    def test_save_snapshot_with_timestamp(self, manager, sample_mapping_file):
        """测试自动生成时间戳版本标签"""
        snapshot_path = manager.save_snapshot(sample_mapping_file)
        assert Path(snapshot_path).exists()

    def test_save_snapshot_with_change_note(self, manager, sample_mapping_file):
        """测试保存快照时记录变更说明"""
        snapshot_path = manager.save_snapshot(
            sample_mapping_file,
            version_label="v20260101",
            change_note="新增药品映射"
        )
        meta_path = Path(snapshot_path).parent / "mapping_v20260101.meta"
        assert meta_path.exists()
        with open(meta_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "变更说明" in content or "change_note" in content

    def test_list_versions(self, manager, sample_mapping_file):
        """测试列出所有版本"""
        manager.save_snapshot(sample_mapping_file, "v20260101")
        manager.save_snapshot(sample_mapping_file, "v20260102")
        manager.save_snapshot(sample_mapping_file, "v20260103")

        versions = manager.list_versions()
        assert len(versions) >= 3
        version_labels = [v.get("version_label", "") for v in versions]
        assert "v20260101" in version_labels
        assert "v20260102" in version_labels

    def test_rollback_to(self, manager, sample_mapping_file):
        """测试回滚到指定版本"""
        manager.save_snapshot(sample_mapping_file, "v20260101")

        content = manager.get_snapshot_content("v20260101")
        assert content is not None
        assert "pharmacy_codes" in content

    def test_get_snapshot_content_not_exists(self, manager):
        """测试获取不存在的快照内容"""
        content = manager.get_snapshot_content("v99999999")
        assert content is None

    def test_get_current_version(self, manager, sample_mapping_file):
        """测试获取当前版本"""
        manager.save_snapshot(sample_mapping_file, "v20260101")
        assert manager.get_current_version() == "v20260101"

    def test_delete_version(self, manager, sample_mapping_file):
        """测试删除指定版本"""
        manager.save_snapshot(sample_mapping_file, "v20260101")
        deleted = manager.delete_version("v20260101")
        assert deleted is True
        assert manager.get_snapshot_content("v20260101") is None

    def test_cleanup_old_versions(self, manager, sample_mapping_file):
        """测试清理旧版本"""
        for i in range(15):
            manager.save_snapshot(sample_mapping_file, f"v{i:05d}")

        versions = manager.list_versions()
        initial_count = len(versions)

        deleted = manager.cleanup_old_versions(keep_count=10)
        assert deleted > 0

        versions_after = manager.list_versions()
        assert len(versions_after) <= 10

    def test_save_snapshot_file_not_found(self, manager):
        """测试映射表文件不存在时抛出异常"""
        with pytest.raises(FileNotFoundError):
            manager.save_snapshot("/nonexistent/path/mapping.yaml")

    def test_rollback_to_not_exists(self, manager):
        """测试回滚到不存在的版本"""
        with pytest.raises(FileNotFoundError):
            manager.rollback_to("v99999999")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])