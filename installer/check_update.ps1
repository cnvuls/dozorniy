param(
    [string]$Repo = "cnvuls/dozorniy"
)

$ErrorActionPreference = "Stop"
$InstallDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VersionFile = Join-Path $InstallDir "version.txt"
$UpdaterScript = Join-Path $InstallDir "update_agent.ps1"
$LogFile = Join-Path $InstallDir "update.log"

function Write-UpdateLog {
    param([string]$Message)
    try {
        $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -Path $LogFile -Value "[$ts] $Message" -Encoding UTF8
    }
    catch {
        # Не роняем задачу, если лог временно недоступен
    }
}

try {
    # Ограничиваем размер лога (~512 КБ), чтобы не разрастался
    if ((Test-Path $LogFile) -and (Get-Item $LogFile).Length -gt 524288) {
        Move-Item -Path $LogFile -Destination "$LogFile.old" -Force -ErrorAction SilentlyContinue
    }

    $LocalVersion = "0.0.0"
    if (Test-Path $VersionFile) {
        $rawLocal = (Get-Content -Path $VersionFile -Raw -Encoding UTF8).Trim().TrimStart("v")
        if ($rawLocal -match '^\d+\.\d+\.\d+$') {
            $LocalVersion = $rawLocal
        }
        else {
            Write-UpdateLog "Некорректный version.txt ('$rawLocal'), используем 0.0.0"
        }
    }
    else {
        Write-UpdateLog "version.txt не найден, используем 0.0.0"
    }

    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ApiUrl = "https://api.github.com/repos/$Repo/releases/latest"
    $Headers = @{ "User-Agent" = "DozorniyUpdater/1.0" }

    $release = Invoke-RestMethod -Uri $ApiUrl -Headers $Headers -TimeoutSec 15
    $RemoteVersion = "$($release.tag_name)".Trim().TrimStart("v")

    if ($RemoteVersion -notmatch '^\d+\.\d+\.\d+$') {
        Write-UpdateLog "Пропуск: неожиданный tag_name '$($release.tag_name)'"
        exit 0
    }

    $hasAgentAsset = $false
    foreach ($asset in $release.assets) {
        if ($asset.name -eq "DozorniyAgent-Setup.exe") {
            $hasAgentAsset = $true
            break
        }
    }
    if (-not $hasAgentAsset) {
        Write-UpdateLog "Пропуск: в релизе v$RemoteVersion нет DozorniyAgent-Setup.exe"
        exit 0
    }

    if ([version]$RemoteVersion -eq [version]$LocalVersion) {
        Write-UpdateLog "Актуально: установлена v$LocalVersion (latest: v$RemoteVersion)"
        exit 0
    }

    Write-UpdateLog "Найдена версия v$RemoteVersion (локальная v$LocalVersion) — запуск обновления"
    & $UpdaterScript -Version $RemoteVersion -Repo $Repo
    Write-UpdateLog "Обновление до v$RemoteVersion завершено"
}
catch {
    Write-UpdateLog "Ошибка проверки/обновления: $($_.Exception.Message)"
    exit 0
}
