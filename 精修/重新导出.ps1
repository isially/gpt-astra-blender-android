#Requires -Version 7.3
[CmdletBinding()]
param([switch]$VerifyOnly, [switch]$SkipBase)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:PYTHONUTF8 = '1'
$env:PYTHONOPTIMIZE = '0'
$py = $env:PYTHON ?? 'python'
$vp = $env:GPU_PYTHON ?? $py
$ff = $env:FFMPEG ?? 'ffmpeg'
$parent = Split-Path -Parent $PSScriptRoot
$env:ANDROID_FONTS = $env:ANDROID_FONTS ?? (Join-Path $parent 'fonts')
$revision = Join-Path $PSScriptRoot '片头修订/重新导出.ps1'
if ($VerifyOnly -or $SkipBase) {
    & $revision -VerifyOnly:$VerifyOnly
    return
}
$ref = @(Get-ChildItem -LiteralPath $parent -File -Filter 'OpenAI Astra*.mp4')
if ($ref.Count -ne 1) {throw '根目录应有一份 OpenAI Astra 开头的原片。'}
if ((Get-FileHash -LiteralPath $ref[0].FullName).Hash -ne '7cb5aa3074ebbd68bafe77ea52539f85907f8d7426a75a54657ceb6cfc02f955') {
    throw '输入与本项目的跟踪轨迹不匹配。使用新素材需要重新跟踪，并调整时序和输入检查。'
}
Push-Location -LiteralPath $PSScriptRoot
try {
    foreach ($path in @('src','output','qa','../交付')) {
        [void][IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot $path))
    }
    foreach ($inputFile in @('whale.png', (Join-Path $env:ANDROID_FONTS 'arialbd.ttf'),
                (Join-Path $env:ANDROID_FONTS 'NotoSansSC-VF.ttf'),
                '../海报设计/排版/送审数据.json','../海报设计/排版/4比3_原图重排/核验.json')) {
        if (!(Test-Path -LiteralPath $inputFile -PathType Leaf)) { throw "缺少 $inputFile，请参阅 README。" }
    }
    & $py -c "import cv2, scipy, PIL, numpy"
    & $vp -c "import torch, cv2, numpy, PIL; assert torch.cuda.is_available(), 'CUDA required'"
    $existing = @(Get-ChildItem -LiteralPath '../交付' -File -Filter '机械觉醒*')
    if ($existing) {
        $backup = New-Item -ItemType Directory -Path ("qa/backup_" + (Get-Date -Format yyyyMMdd_HHmmss))
        foreach ($item in $existing) {Copy-Item -LiteralPath $item.FullName -Destination $backup.FullName}
    }
    & $ff -nostdin -loglevel error -y -i $ref[0].FullName -an -pix_fmt bgr24 -fps_mode passthrough -f rawvideo 'src/bgr.raw'
    if ((Get-Item -LiteralPath 'src/bgr.raw').Length -ne 11216102400) {throw '帧数或分辨率不匹配。'}
    & $ff -nostdin -loglevel error -y -i $ref[0].FullName -vn -ar 48000 -ac 2 -c:a pcm_f32le 'src/reference.wav'
    & $vp master.py 97 1802
    & $py poster.py
    & $py intro.py
    & $py mix.py
    & $ff -nostdin -loglevel error -y -i 'output/联剪.wav' -af 'volume=4.6dB' -c:a pcm_s24le 'output/混音母带.wav'
    & $py encode.py
    & $py tag.py
    & $py qc.py
    & $revision
} finally {
    Pop-Location
}
