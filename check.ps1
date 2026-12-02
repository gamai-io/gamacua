$p = 'C:\Users\renato\gama_hc_daemon_v2.ps1'
try {
  $txt = Get-Content -Raw $p
  $null = [ScriptBlock]::Create($txt)
  Write-Output "SYNTAX_OK"
} catch {
  Write-Output ("SYNTAX_ERR: " + $_.Exception.Message)
}
