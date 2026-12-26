param(
    [Parameter(Mandatory = $true)]
    [string]$Version,

    [string]$Repo = "cnvuls/dozorniy"
)

$ErrorActionPreference = "Stop"

# Убираем возможный ведущий символ "v" (например v1.0.1 -> 1.0.1) и строго валидируем формат
$CleanVersion = $Version.Trim().TrimStart("v")
if ($CleanVersion -notmatch '^\d+\.\d+\.\d+$') {
    throw "Некорректный формат версии: '$Version' (ожидается X.Y.Z)"
}
$DownloadUrl = "https://github.com/$Repo/releases/download/v$CleanVersion/DozorniyAgent-Setup.exe"
$TempInstaller = Join-Path $env:TEMP "DozorniyAgent-Setup-$CleanVersion.exe"

Write-Host "[Dozorniy Updater] Скачивание версии $CleanVersion из $DownloadUrl ..."

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $DownloadUrl -OutFile $TempInstaller -UseBasicParsing

    if (-not (Test-Path $TempInstaller) -or (Get-Item $TempInstaller).Length -lt 102400) {
        throw "Скачанный файл отсутствует или подозрительно мал: $TempInstaller"
    }

    Write-Host "[Dozorniy Updater] Тихая установка DozorniyAgent-Setup.exe ..."
    $proc = Start-Process -FilePath $TempInstaller `
        -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" `
        -Wait -PassThru

    if ($proc.ExitCode -ne 0) {
        throw "Установщик завершился с кодом $($proc.ExitCode)"
    }

    Write-Host "[Dozorniy Updater] Готово: установлена версия $CleanVersion."
}
finally {
    if (Test-Path $TempInstaller) {
        Remove-Item -Path $TempInstaller -Force -ErrorAction SilentlyContinue
    }
}
