"""药品编码映射表管理模块

管理药房码/HIS码/医保码三方映射，支持多版本映射表、冲突检测、待映射清单输出。
"""

import os
import yaml
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class MappingRecord:
    """单条映射记录"""
    pharmacy_code: str
    his_code: str
    medical_code: str
    drug_name: str = ""
    specification: str = ""
    unit: str = ""
    version: str = "1.0"
    created_at: str = ""
    updated_at: str = ""


@dataclass
class MappingConflict:
    """映射冲突记录"""
    pharmacy_code: str
    mapped_codes: List[str]
    conflict_type: str  # MULTIPLE_HIS, MULTIPLE_MEDICAL


@dataclass
class UnmappedCode:
    """未映射代码记录"""
    pharmacy_code: str
    target_system: str  # HIS, MEDICAL
    record: Optional[Dict] = None


class CodeMapper:
    """药品编码映射表管理器

    支持：
    - 从 YAML 文件加载映射表
    - 多版本映射表并存
    - 药房码 -> HIS码/医保码 查询
    - 冲突检测（同一药房码映射到多个目标码）
    - 映射缺失时输出待映射清单
    """

    def __init__(self):
        # 使用 (pharmacy_code, version) 作为复合键存储，支持多版本并存
        # 每条记录都保留，不覆盖
        self._all_mappings: List[MappingRecord] = []
        # 同时维护一份 pharmacy_code -> latest version record 的快速查询
        self.mappings: Dict[str, MappingRecord] = {}
        self.version: str = "1.0"
        self.mapping_path: Optional[str] = None
        self.conflicts: List[MappingConflict] = []
        self.unmapped_codes: List[UnmappedCode] = []

    def load_mapping_table(self, yaml_path: str) -> bool:
        """加载映射表

        Args:
            yaml_path: 映射表 YAML 文件路径

        Returns:
            bool: 加载是否成功
        """
        if not os.path.exists(yaml_path):
            raise FileNotFoundError(f"映射表文件不存在: {yaml_path}")

        self.mapping_path = yaml_path

        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if not data:
            raise ValueError("映射表文件为空")

        # 读取版本
        self.version = data.get('version', '1.0')

        # 读取映射记录 - 先全部存储到 _all_mappings（保留所有记录）
        mappings_data = data.get('mappings')
        # 只有当 mappings 字段完全不存在时才报错，空列表是合法的
        if mappings_data is None:
            raise ValueError("映射表中未找到 mappings 字段")

        for item in mappings_data:
            record = MappingRecord(
                pharmacy_code=str(item.get('pharmacy_code', '')),
                his_code=str(item.get('his_code', '')),
                medical_code=str(item.get('medical_code', '')),
                drug_name=item.get('drug_name', ''),
                specification=item.get('specification', ''),
                unit=item.get('unit', ''),
                version=item.get('version', self.version),
                created_at=item.get('created_at', ''),
                updated_at=item.get('updated_at', '')
            )
            # 保留所有记录到列表
            self._all_mappings.append(record)
            # latest version record 覆盖之前的版本（用于快速查询）
            self.mappings[record.pharmacy_code] = record

        # 检测冲突
        self._detect_conflicts()

        return True

    def _detect_conflicts(self):
        """检测映射表冲突：同一药房码映射到多个 HIS 码或医保码（同版本内）"""
        self.conflicts = []

        # 按 (pharmacy_code, version) 分组检测冲突
        # 同一药房码在同一版本内映射到多个 HIS 码 -> 冲突
        versioned_records: Dict[Tuple[str, str], List[MappingRecord]] = {}
        for record in self._all_mappings:
            version_key = (record.pharmacy_code, record.version)
            if version_key not in versioned_records:
                versioned_records[version_key] = []
            versioned_records[version_key].append(record)

        for (pharmacy_code, version), records in versioned_records.items():
            his_codes = [r.his_code for r in records if r.his_code]
            medical_codes = [r.medical_code for r in records if r.medical_code]

            # 检查同一药房码+版本是否映射到多个 HIS 码
            unique_his = list(set(his_codes))
            if len(unique_his) > 1:
                self.conflicts.append(MappingConflict(
                    pharmacy_code=pharmacy_code,
                    mapped_codes=unique_his,
                    conflict_type="MULTIPLE_HIS"
                ))

            # 检查同一药房码+版本是否映射到多个医保码
            unique_medical = list(set(medical_codes))
            if len(unique_medical) > 1:
                self.conflicts.append(MappingConflict(
                    pharmacy_code=pharmacy_code,
                    mapped_codes=unique_medical,
                    conflict_type="MULTIPLE_MEDICAL"
                ))

    def map_code(self, pharmacy_code: str, target_system: str = "HIS") -> Optional[str]:
        """将药房码映射到目标系统码

        Args:
            pharmacy_code: 药房码
            target_system: 目标系统（HIS 或 MEDICAL）

        Returns:
            映射后的码，若不存在则返回 None 并记录到待映射清单
        """
        if pharmacy_code not in self.mappings:
            self.unmapped_codes.append(UnmappedCode(
                pharmacy_code=pharmacy_code,
                target_system=target_system
            ))
            return None

        record = self.mappings[pharmacy_code]

        if target_system.upper() == "HIS":
            if not record.his_code:
                self.unmapped_codes.append(UnmappedCode(
                    pharmacy_code=pharmacy_code,
                    target_system=target_system,
                    record={"pharmacy_code": pharmacy_code, "his_code": "", "medical_code": record.medical_code}
                ))
                return None
            return record.his_code
        elif target_system.upper() == "MEDICAL":
            if not record.medical_code:
                self.unmapped_codes.append(UnmappedCode(
                    pharmacy_code=pharmacy_code,
                    target_system=target_system,
                    record={"pharmacy_code": pharmacy_code, "his_code": record.his_code, "medical_code": ""}
                ))
                return None
            return record.medical_code
        else:
            raise ValueError(f"不支持的目标系统: {target_system}")

    def get_his_code(self, pharmacy_code: str) -> Optional[str]:
        """获取药房码对应的 HIS 码"""
        return self.map_code(pharmacy_code, "HIS")

    def get_medical_code(self, pharmacy_code: str) -> Optional[str]:
        """获取药房码对应的医保码"""
        return self.map_code(pharmacy_code, "MEDICAL")

    def get_record(self, pharmacy_code: str) -> Optional[MappingRecord]:
        """获取药房码对应的完整映射记录"""
        return self.mappings.get(pharmacy_code)

    def get_all_pharmacy_codes(self) -> List[str]:
        """获取所有药房码列表"""
        return list(self.mappings.keys())

    def get_unmapped_codes(self) -> List[UnmappedCode]:
        """获取待映射清单"""
        return self.unmapped_codes

    def save_unmapped_codes(self, output_path: str = "unmapped_codes.csv") -> bool:
        """将待映射清单保存为 CSV 文件

        Args:
            output_path: 输出文件路径

        Returns:
            bool: 保存是否成功
        """
        if not self.unmapped_codes:
            return True

        import csv

        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['pharmacy_code', 'target_system', 'pharmacy_code_in_record', 'his_code_in_record', 'medical_code_in_record'])
            for um in self.unmapped_codes:
                writer.writerow([
                    um.pharmacy_code,
                    um.target_system,
                    um.record.get('pharmacy_code', '') if um.record else '',
                    um.record.get('his_code', '') if um.record else '',
                    um.record.get('medical_code', '') if um.record else ''
                ])

        return True

    def get_conflicts(self) -> List[MappingConflict]:
        """获取映射冲突列表"""
        return self.conflicts

    def has_conflicts(self) -> bool:
        """检查是否存在映射冲突"""
        return len(self.conflicts) > 0

    def get_version(self) -> str:
        """获取当前映射表版本"""
        return self.version

    def get_mapping_count(self) -> int:
        """获取映射记录总数"""
        return len(self.mappings)