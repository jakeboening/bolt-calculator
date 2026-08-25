# BoltCalc NX Add-In installer: sets user-scope env so NX loads the ribbon.
# Re-runnable.  Fully quit NX and restart after running.
$addin = $PSScriptRoot
$home_ = Split-Path (Split-Path $addin)   # ...\bolt-calculator

$existing = [Environment]::GetEnvironmentVariable("UGII_USER_DIR", "User")
if ($existing -and $existing -ne $addin) {
    Write-Warning "UGII_USER_DIR already set to '$existing'."
    Write-Warning "Merge nx\addin\startup and nx\addin\application into that root instead of overwriting."
    exit 1
}
[Environment]::SetEnvironmentVariable("UGII_USER_DIR", $addin, "User")
[Environment]::SetEnvironmentVariable("BOLTCALC_HOME", $home_, "User")
Write-Host "UGII_USER_DIR  = $addin"
Write-Host "BOLTCALC_HOME  = $home_"
Write-Host "Restart NX. Modeling ribbon tab 'Bolted Joint' -> Check / Solve / Clear."
