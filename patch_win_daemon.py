import pathlib

src = pathlib.Path("/tmp/hc_shots/daemon.ps1")
dst = pathlib.Path("/tmp/hc_shots/daemon_v2.ps1")
s = src.read_text(encoding="utf-8", errors="replace")

OLD = '''function HC($cmd) {
  $bf = BrainFwd $cmd
  if ($null -ne $bf) { return $bf }
  try { return HC_inner $cmd }

  catch { return @{ok=$false; err=("greska: " + $_.Exception.Message).Substring(0,[Math]::Min(120,("greska: " + $_.Exception.Message).Length))} }
}'''

NEW = r'''function HC($cmd) {
  $bf = BrainFwd $cmd
  if ($null -ne $bf) { return $bf }
  $isAct = $false
  foreach ($p in @("type ", "tap ", "click ", "key ", "key_combo ", "drag ", "scroll ", "uiact ")) {
    if ($cmd.StartsWith($p)) { $isAct = $true; break }
  }
  $h0 = ""
  if ($isAct) {
    $ok0 = Shot
    if ($ok0) { $h0 = (Get-FileHash $SHOT -Algorithm SHA256).Hash }
  }
  $r = $null
  try {
    $r = HC_inner $cmd
  } catch {
    $m = "greska: " + $_.Exception.Message
    if ($m.Length -gt 120) { $m = $m.Substring(0, 120) }
    return @{ok=$false; err=$m}
  }
  if ($isAct -and ($h0 -ne "")) {
    Start-Sleep -Milliseconds 350
    $ok1 = Shot
    if ($ok1) {
      $h1 = (Get-FileHash $SHOT -Algorithm SHA256).Hash
      if ($h0 -eq $h1) {
        if ($r -is [hashtable]) {
          $r["changed"] = $false
          if ($r["ok"] -eq $true) { $r["ok"] = $false; $r["why"] = "no_visual_change" }
        } else {
          $r | Add-Member -NotePropertyName changed -NotePropertyValue $false -Force
          if ($r.ok -eq $true) {
            $r.ok = $false
            $r | Add-Member -NotePropertyName why -NotePropertyValue "no_visual_change" -Force
          }
        }
      } else {
        if ($r -is [hashtable]) { $r["changed"] = $true }
        else { $r | Add-Member -NotePropertyName changed -NotePropertyValue $true -Force }
      }
    }
  }
  return $r
}'''

assert OLD in s, "HC() blok nije nađen"
dst.write_text(s.replace(OLD, NEW), encoding="utf-8")
print("v2 pripremljen:", len(dst.read_text(encoding="utf-8")), "B")
