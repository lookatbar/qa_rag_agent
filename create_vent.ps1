# 激活虚拟环境(PowerShell)
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
# 创建虚拟环境
python -m .venv .venv
.\.venv\Scripts\Activate.ps1