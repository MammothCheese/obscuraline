# OBSCURA LINE in a web browser, built on Windows: as emu/build.sh, with the emsdk in %USERPROFILE%\emsdk.
#   powershell -ExecutionPolicy Bypass -File emu\build.ps1          the English edition -> docs\play\obscura.js
#   powershell -ExecutionPolicy Bypass -File emu\build.ps1 ja       the Japanese edition -> docs\play\obscura_ja.js
$ErrorActionPreference = 'Stop'
$env:EMSDK_QUIET = 1
. "$env:USERPROFILE\emsdk\emsdk_env.ps1" *> $null
$root = Split-Path -Parent $PSScriptRoot
$src = $root; $out = Join-Path $root 'docs\play\obscura.js'; $name = 'ObscuraLine'
if ($args.Count -gt 0 -and $args[0] -eq 'ja') {
    $src = Join-Path ([IO.Path]::GetTempPath()) ('obscura-ja-' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory $src | Out-Null
    Get-ChildItem $root -Force | Where-Object { $_.Name -notin @('build', '.git') } | Copy-Item -Destination $src -Recurse
    Push-Location $src
    $env:PYTHONIOENCODING = 'utf-8'
    & py -3 tools/ja/apply_ja.py; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & py -3 tools/content.py | Out-Null; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Pop-Location
    $out = Join-Path $root 'docs\play\obscura_ja.js'; $name = 'ObscuraLineJA'
}
Push-Location $src
$args_ = @('-O2', '-DDINGHY_HOST', '-DDINGHY_WEB', '-DAPP_VER="web"', '-Wno-unused-function',
           '-Ifirmware/hal', '-Ifirmware/src', '-Ifirmware/gen', 'firmware/src/obscura.c',
           '-o', $out,
           '-sASYNCIFY', '-sINVOKE_RUN=0', '-sMODULARIZE', "-sEXPORT_NAME=$name", '-sENVIRONMENT=web',
           '-sEXPORTED_RUNTIME_METHODS=callMain,HEAPU8,HEAPU16,HEAP16',
           '-sSINGLE_FILE', '-sINITIAL_MEMORY=67108864', '-sSTACK_SIZE=1048576')
& emcc @args_
$code = $LASTEXITCODE
Pop-Location
if ($code -ne 0) { exit $code }
Get-ChildItem $out | Select-Object Name, Length
