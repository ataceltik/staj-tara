param(
    [ValidateSet("all", "claude", "codex", "antigravity")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "skills\staj-tara"
$paths = @{
    claude      = ".claude\skills\staj-tara"
    codex       = ".agents\skills\staj-tara"
    antigravity = ".gemini\config\skills\staj-tara"
}
$names = if ($Target -eq "all") { $paths.Keys } else { @($Target) }

foreach ($name in $names) {
    $dest = Join-Path $HOME $paths[$name]
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Copy-Item -Recurse $src $dest
    Write-Host "Kuruldu: $dest"
}
Write-Host "Ajanini yeniden baslat ve 'staj kur' yaz."
