# 切换到脚本所在目录
Set-Location -Path $PSScriptRoot

# 虚拟环境 Python 解释器路径
$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Error "Virtual environment not found: $venvPython. Run create_vent.ps1 first."
    exit 1
}

# 直接使用 venv 的 python 启动 FastAPI（热重载模式），无需 Activate.ps1
& $venvPython -m uvicorn app.main:app --reload --host 0.0.0.0 --port 3001
