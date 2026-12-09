# Сохраняет inventory для Ansible из состояния OpenTofu.
#
#     ./Write-Inventory.ps1            # путь по умолчанию: ../ansible/inventory.ini
#     ./Write-Inventory.ps1 -Path X    # свой путь
#
# Почему не ">" из PowerShell: перенаправление в Windows PowerShell 5.1
# записывает UTF-16, а Ansible ожидает обычный UTF-8. Скрипт пишет UTF-8
# без BOM, чтобы файл был одинаковым на любой машине.

[CmdletBinding()]
param(
    [string]$Path = (Join-Path $PSScriptRoot '..\ansible\inventory.ini')
)

$ErrorActionPreference = 'Stop'

$tofu = Get-Command tofu -ErrorAction SilentlyContinue
if ($null -eq $tofu) {
    # Портативная установка курса, если tofu нет в PATH
    $portable = Join-Path (Split-Path $PSScriptRoot -Parent) '..\tools\tofu\tofu.exe'
    if (Test-Path $portable) { $tofu = $portable }
    else { throw 'tofu не найден ни в PATH, ни в tools\tofu' }
}
$tofuPath = if ($tofu -is [System.Management.Automation.ApplicationInfo]) { $tofu.Source } else { $tofu }

$inventory = & $tofuPath output -raw ansible_inventory
if ([string]::IsNullOrWhiteSpace($inventory)) {
    throw 'tofu output -raw ansible_inventory вернул пустой результат. Выполните tofu apply.'
}

$fullPath = (New-Item -ItemType File -Path $Path -Force).FullName
# UTF-8 без BOM: PowerShell 5.1 не умеет этого просто, поэтому через .NET
[System.IO.File]::WriteAllText($fullPath, $inventory, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Inventory сохранён: $fullPath"
