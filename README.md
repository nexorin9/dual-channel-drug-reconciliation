# 双通道药品对账系统

医院双通道药品（国谈药）从「药房在库/在途 → HIS 计费 → 医保上传」三向数据比对工具，输出异常台账与可打印会签单据。

## 功能特性

- **三向比对规则 DSL 引擎**：按「药品编码+规格+批号」字段级精确匹配，支持映射表缺失时的模糊降级匹配
- **异常分类器**：将比对结果分为漏计费、在途（在库但未计费）、在库差异（批号级）
- **对账说明单生成器**：生成符合院内公文习惯的可打印对账说明单（含会签栏）
- **CLI 入口**：一条命令完成导入→比对→报告全流程
- **审计日志**：每次对账操作详细记录，符合飞检/内审要求
- **数据质量检查**：导入时校验字段完整性，输出质量报告
- **多格式导出**：支持 CSV/Excel/JSON 导出异常台账

## 快速体验

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行对账（使用样例数据）
python main.py \
  --pharmacy data/sample/pharmacy_stock_sample.csv \
  --his data/sample/his_billing_sample.csv \
  --medical data/sample/medical_upload_sample.csv \
  --mapping data/sample/drug_code_mapping.yaml \
  --output output/

# 3. 查看输出
# - 异常台账：output/anomaly_records.csv
# - 对账说明单：output/reconciliation_report.html
```

## 项目结构

```
dual-channel-drug-reconciliation/
├── src/
│   ├── __init__.py
│   ├── data_loader.py         # 数据加载模块
│   ├── reconciliation_engine.py # 三向比对规则 DSL
│   ├── anomaly_classifier.py  # 异常分类器
│   ├── confidence_scorer.py   # 置信度打分
│   ├── report_generator.py    # 对账说明单生成
│   ├── printable_output.py    # 可打印格式输出
│   ├── audit_logger.py        # 审计日志
│   ├── code_mapper.py         # 药品编码映射表
│   ├── in_transit_handler.py  # 在途药品处理
│   ├── degraded_matcher.py   # 降级匹配
│   ├── data_validator.py      # 数据质量检查
│   ├── config_manager.py     # 配置文件管理
│   ├── summary_stats.py      # 异常汇总统计
│   ├── logging_config.py     # 日志配置
│   ├── error_handler.py      # 错误处理
│   └── cli.py                # CLI 入口
├── tests/                     # 单元测试
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_reconciliation_engine.py
│   ├── test_anomaly_classifier.py
│   ├── test_confidence_scorer.py
│   ├── test_report_generator.py
│   ├── test_printable_output.py
│   ├── test_audit_logger.py
│   ├── test_code_mapper.py
│   ├── test_in_transit_handler.py
│   ├── test_degraded_matcher.py
│   ├── test_data_validator.py
│   ├── test_config_manager.py
│   ├── test_summary_stats.py
│   ├── test_logging_config.py
│   ├── test_error_handler.py
│   ├── test_integration.py
│   └── test_cli.py
├── data/sample/               # 脱敏样例数据
│   ├── pharmacy_stock_sample.csv   # 药房在库台账样例
│   ├── his_billing_sample.csv     # HIS 计费记录样例
│   ├── medical_upload_sample.csv   # 医保上传记录样例
│   ├── drug_code_mapping.yaml      # 药品编码映射表样例
│   └── README.md                   # 样例数据说明
├── config/                    # 配置文件模板
│   ├── default_config.yaml     # 默认配置
│   ├── mapping_template.yaml  # 映射表模板
│   ├── time_windows_template.yaml  # 时间窗口配置模板
│   ├── scoring_weights_template.yaml  # 评分权重配置模板
│   └── anomaly_thresholds_template.yaml  # 异常阈值配置模板
├── templates/                 # 报告模板
│   └── reconciliation_report.html  # 对账说明单模板
├── scripts/                   # 辅助脚本
│   ├── validate_end_to_end.py # 端到端验收脚本
│   └── run_demo.bat           # Windows 一键运行脚本
├── output/                    # 输出目录（运行时生成）
├── logs/                      # 日志目录（运行时生成）
├── coverage/                  # 测试覆盖率报告
├── README.md                  # 本文件
├── requirements.txt           # Python 依赖
└── main.py                    # 项目入口
```

## 安装依赖

### 环境要求

- Python 3.8 或更高版本
- Windows/Linux/macOS 均支持

### 安装步骤

```bash
# 1. 克隆项目（略）
# 2. 进入项目目录
cd dual-channel-drug-reconciliation

# 3. 创建虚拟环境（推荐）
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 验证安装
python main.py --help
```

### 依赖说明

| 依赖包 | 版本 | 用途 |
|--------|------|------|
| pandas | >=2.0.0 | 数据加载与处理 |
| pyyaml | >=6.0 | 配置文件解析 |
| pytest | >=7.0.0 | 单元测试框架 |
| pytest-cov | >=4.0.0 | 测试覆盖率 |
| jinja2 | >=3.0.0 | 报告模板渲染 |

## 使用说明

### 基本用法

```bash
python main.py \
  --pharmacy <药房在库台账CSV路径> \
  --his <HIS计费记录CSV路径> \
  --medical <医保上传记录CSV路径> \
  --mapping <药品编码映射表YAML路径> \
  --output <输出目录路径>
```

### 完整参数说明

| 参数 | 必需 | 说明 | 示例 |
|------|------|------|------|
| `--pharmacy` | 是 | 药房在库台账 CSV 文件路径 | `data/stock.csv` |
| `--his` | 是 | HIS 计费记录 CSV 文件路径 | `data/his.csv` |
| `--medical` | 是 | 医保上传记录 CSV 文件路径 | `data/medical.csv` |
| `--mapping` | 是 | 药品编码映射表 YAML 文件路径 | `config/mapping.yaml` |
| `--output` | 是 | 输出目录路径（会自动创建） | `output/` |
| `--format` | 否 | 报告输出格式，默认 `html` | `html` / `pdf` |
| `--config` | 否 | 配置文件路径，默认 `config/default_config.yaml` | `config/custom.yaml` |
| `--interactive` | 否 | 启用交互式确认模式 | - |
| `--verbose` | 否 | 显示详细日志 | - |
| `--chunk-size` | 否 | 大文件分批读取大小，默认 10000 | `20000` |

### 数据格式说明

#### 药房在库台账 CSV 字段

| 字段名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| 药品编码 | 字符串 | 是 | 药房系统内的药品唯一编码 |
| 规格 | 字符串 | 是 | 药品规格，如 `0.25g*24粒` |
| 批号 | 字符串 | 是 | 药品批号，用于追溯 |
| 在库数量 | 整数 | 是 | 当前库存数量 |
| 有效期内 | 日期 | 是 | 药品有效期，格式 YYYY-MM-DD |

#### HIS 计费记录 CSV 字段

| 字段名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| 药品编码 | 字符串 | 是 | HIS 系统内的药品编码 |
| 规格 | 字符串 | 是 | 药品规格 |
| 计费时间 | 日期时间 | 是 | 计费发生时间，格式 YYYY-MM-DD HH:MM:SS |
| 计费数量 | 整数 | 是 | 本次计费数量 |
| 患者ID脱敏 | 字符串 | 否 | 脱敏后的患者标识 |

#### 医保上传记录 CSV 字段

| 字段名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| 药品编码 | 字符串 | 是 | 医保系统内的药品编码 |
| 规格 | 字符串 | 是 | 药品规格 |
| 上传时间 | 日期时间 | 是 | 上传至医保平台时间 |
| 上传数量 | 整数 | 是 | 本次上传数量 |
| 医保支付金额 | 浮点数 | 是 | 医保支付金额（元） |

### 配置说明

#### 药品编码映射表（YAML）

```yaml
version: "1.0"

mappings:
  - pharmacy_code: "P001"        # 药房码
    his_code: "H001"             # HIS 码
    medical_code: "M001"         # 医保码
    drug_name: "阿莫西林胶囊"      # 药品名称（可选）
    specification: "0.25g*24粒"  # 规格（可选）
    unit: "盒"                    # 单位（可选）
    version: "1.0"
    created_at: "2026-01-01"
    updated_at: "2026-01-01"
```

#### 时间窗口配置

在 `config/default_config.yaml` 中配置在途药品判定时间窗口：

```yaml
time_window_hours: 24  # 默认 24 小时内在途判定为正常
```

#### 异常分类阈值

```yaml
anomaly_thresholds:
  quantity_diff_ratio: 0.05   # 数量差异阈值（5%）
  confidence_threshold: 0.6   # 置信度阈值
```

#### 评分权重配置

```yaml
scoring_weights:
  exact_match: 1.0           # 精确匹配
  fuzzy_match: 0.8           # 模糊匹配
  degraded_match: 0.6         # 降级匹配
  time_window_bonus: 0.1      # 时间窗口内加分
  time_window_penalty: -0.2   # 超时扣分
  missing_billing: 0.3        # 漏计费权重
  stock_mismatch: 0.2         # 在库差异权重
  in_transit: 0.1             # 在途权重
```

### 输出说明

#### 异常台账 CSV

字段包括：

- `药品编码` / `药品名称` / `规格` / `批号`
- `差异类型`：MISSING_BILLING（漏计费）、IN_TRANSIT（在途）、STOCK_MISMATCH（在库差异）
- `置信度`：0.0-1.0，分数越高越确信为异常
- `匹配状态`：EXACT（精确）、FUZZY（模糊）、DEGRADED（降级）
- `差异说明`：简要描述差异原因

#### 对账说明单 HTML

包含：

- 标题：对账说明单
- 日期区间：对账时间范围
- 异常汇总：各类异常数量统计
- 异常明细表：每条异常的详细信息
- 会签栏：科主任签字栏、医保办签字栏、日期栏

## 常见问题

### Q1: 运行时报错「文件不存在」

**A**: 请检查文件路径是否正确。路径应相对于当前工作目录，或使用绝对路径。

```bash
# 错误示例（路径不存在）
python main.py --pharmacy data/stock.csv ...

# 正确示例
python main.py --pharmacy data/sample/pharmacy_stock_sample.csv ...
```

### Q2: 映射表缺失药品编码怎么办？

**A**: 程序会生成 `unmapped_codes.csv` 文件，列出所有未映射的药品编码。请补充映射表后重新运行。

### Q3: 如何调整异常判定阈值？

**A**: 修改 `config/default_config.yaml` 中的 `anomaly_thresholds` 配置项。

### Q4: 报告生成失败怎么办？

**A**: 检查 `templates/` 目录是否存在 `reconciliation_report.html` 模板。程序内置有回退机制，即使模板不存在也会生成基础 HTML 报告。

### Q5: 大文件处理内存不足怎么办？

**A**: 使用 `--chunk-size` 参数分批处理：

```bash
python main.py ... --chunk-size 5000
```

### Q6: 如何查看详细日志？

**A**: 使用 `--verbose` 参数：

```bash
python main.py ... --verbose
```

日志文件保存在 `logs/` 目录下。

## 适用岗位

- **药房管理员**：每月月底对账，核查双通道药品库存与计费差异
- **医保办科员**：异常预警核查，准备对账说明单供会签
- **护士长**：飞行检查前自查，核实药品使用规范性
- **信息科**：系统集成、接口配置、数据质量监控

## 业务场景说明

### 场景一：月底对账（药房管理员）

1. 每月末，从药房系统导出当月在库台账
2. 从 HIS 系统导出当月计费记录
3. 从医保平台导出当月上传记录
4. 运行本工具生成异常台账
5. 核查异常药品，填写对账说明单
6. 提交科长签字后存档

### 场景二：异常预警（医保办科员）

1. 收到药品异常预警通知
2. 导入相关时间段的三份数据
3. 查看异常台账，快速定位问题药品
4. 生成对账说明单提交会签
5. 跟进处理结果

### 场景三：飞检自查（护士长）

1. 接到飞行检查通知后，下载检查清单
2. 导入自查时间段的数据
3. 运行对账工具生成报告
4. 核对异常项目，准备说明材料
5. 打印对账说明单备查

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI 入口                           │
│                        (main.py)                           │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│  数据加载模块  │   │  映射表管理模块   │   │  配置文件管理  │
│ (data_loader) │   │  (code_mapper)   │   │(config_manager)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
              ┌───────────────────────────┐
              │    三向比对规则 DSL 引擎    │
              │   (reconciliation_engine)  │
              └───────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ 异常分类器     │   │  在途药品处理器  │   │  降级匹配器    │
│(anomaly_class)│   │(in_transit_hdlr)│   │(degraded_matcher)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │
        ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ 置信度打分器   │   │  审计日志模块    │   │  数据校验器    │
│(confid_scorer)│   │ (audit_logger)  │   │(data_validator)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │
        ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ 报告生成器     │   │  可打印输出器    │   │  异常汇总统计  │
│(report_gen)   │   │(printable_output)│   │(summary_stats) │
└───────────────┘   └─────────────────┘   └───────────────┘
```

## 测试

### 运行单元测试

```bash
# 运行所有测试
pytest -v

# 运行特定模块测试
pytest tests/test_data_loader.py -v

# 运行带覆盖率测试
pytest --cov=src --cov-report=term-missing
```

### 端到端验收

```bash
# 运行验收脚本
python scripts/validate_end_to_end.py

# 或使用快捷脚本（Windows）
scripts\run_demo.bat
```

## 许可证

本项目仅供学习研究使用。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |