"""
映射表版本管理器
追踪映射表历史版本，支持快照保存与回滚
"""
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any


class MappingVersionManager:
    """映射表版本管理器（单例模式）"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._history_dir = Path("mappings/history")
            self._current_version = None
            MappingVersionManager._initialized = True

    def set_history_dir(self, history_dir: str):
        """设置历史版本存储目录"""
        self._history_dir = Path(history_dir)
        self._history_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, mapping_yaml_path: str, version_label: str = None,
                     change_note: str = "") -> str:
        """
        保存映射表快照

        Args:
            mapping_yaml_path: 映射表文件路径
            version_label: 版本标签（可选，默认用时间戳）
            change_note: 变更说明

        Returns:
            快照文件路径
        """
        mapping_path = Path(mapping_yaml_path)
        if not mapping_path.exists():
            raise FileNotFoundError(f"映射表文件不存在: {mapping_yaml_path}")

        # 生成版本标签
        if version_label is None:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            version_label = f"v{timestamp}"

        # 确保历史目录存在
        self._history_dir.mkdir(parents=True, exist_ok=True)

        # 快照文件名
        snapshot_name = f"mapping_{version_label}.yaml"
        snapshot_path = self._history_dir / snapshot_name

        # 复制文件
        shutil.copy2(mapping_path, snapshot_path)

        # 记录版本元数据
        meta_path = self._history_dir / f"mapping_{version_label}.meta"
        meta_content = {
            "version_label": version_label,
            "snapshot_file": str(snapshot_path),
            "source_file": str(mapping_path.absolute()),
            "created_at": datetime.now().isoformat(),
            "change_note": change_note
        }

        with open(meta_path, "w", encoding="utf-8") as f:
            for key, value in meta_content.items():
                f.write(f"# {key}: {value}\n")

        self._current_version = version_label
        return str(snapshot_path)

    def list_versions(self) -> List[Dict[str, Any]]:
        """
        列出所有历史版本

        Returns:
            版本列表，每项包含 version_label, created_at, change_note
        """
        self._history_dir.mkdir(parents=True, exist_ok=True)
        versions = []

        for meta_file in sorted(self._history_dir.glob("*.meta")):
            version_info = {}
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("# ") and ": " in line:
                            key_value = line[2:].split(": ", 1)
                            if len(key_value) == 2:
                                key, value = key_value
                                version_info[key] = value
                if "version_label" in version_info:
                    versions.append(version_info)
            except Exception:
                continue

        return versions

    def rollback_to(self, version_label: str) -> str:
        """
        回滚到指定版本

        Args:
            version_label: 版本标签

        Returns:
            回滚后的映射表文件路径
        """
        snapshot_name = f"mapping_{version_label}.yaml"
        snapshot_path = self._history_dir / snapshot_name

        if not snapshot_path.exists():
            raise FileNotFoundError(f"版本不存在: {version_label}")

        # 读取快照内容作为返回值
        with open(snapshot_path, "r", encoding="utf-8") as f:
            content = f.read()

        self._current_version = version_label
        return content

    def get_snapshot_content(self, version_label: str) -> Optional[str]:
        """
        获取指定版本的快照内容

        Args:
            version_label: 版本标签

        Returns:
            快照内容，如果不存在返回 None
        """
        snapshot_name = f"mapping_{version_label}.yaml"
        snapshot_path = self._history_dir / snapshot_name

        if not snapshot_path.exists():
            return None

        with open(snapshot_path, "r", encoding="utf-8") as f:
            return f.read()

    def get_current_version(self) -> Optional[str]:
        """获取当前版本标签"""
        return self._current_version

    def delete_version(self, version_label: str) -> bool:
        """
        删除指定版本

        Args:
            version_label: 版本标签

        Returns:
            是否删除成功
        """
        snapshot_name = f"mapping_{version_label}.yaml"
        snapshot_path = self._history_dir / snapshot_name
        meta_path = self._history_dir / f"mapping_{version_label}.meta"

        deleted = False
        if snapshot_path.exists():
            snapshot_path.unlink()
            deleted = True
        if meta_path.exists():
            meta_path.unlink()

        if self._current_version == version_label:
            self._current_version = None

        return deleted

    def cleanup_old_versions(self, keep_count: int = 10) -> int:
        """
        清理旧版本，保留最近 N 个版本

        Args:
            keep_count: 保留的版本数量

        Returns:
            删除的版本数量
        """
        versions = self.list_versions()
        if len(versions) <= keep_count:
            return 0

        deleted_count = 0
        versions_to_delete = versions[:-keep_count]

        for version_info in versions_to_delete:
            if self.delete_version(version_info.get("version_label", "")):
                deleted_count += 1

        return deleted_count