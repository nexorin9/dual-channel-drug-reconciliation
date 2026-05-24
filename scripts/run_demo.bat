@echo off
REM Dual Channel Drug Reconciliation - Demo Runner
REM 双通道药品对账 - 一键运行验收脚本

echo ====================================
echo 双通道药品对账 - 快速体验
echo ====================================
echo.

cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    exit /b 1
)

REM Run the validation script
echo 正在运行端到端验收测试...
echo.

python scripts\validate_end_to_end.py --verbose

echo.
echo ====================================
echo 运行完成
echo ====================================
pause