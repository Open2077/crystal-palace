<#
  Crystal Palace: undo the newest deploy on the staging server (-Where Staging) or the live server (-Where Live).
  The server goes back exactly as it was before that deploy (server.jsonc byte for byte when nobody edited
  it since; the resource folders move into the backup, nothing is deleted), restarts, and must listen with
  as many resources running as before. Running it again steps back one more deploy.
  Where the servers are comes from servers.json next to this script (see servers.example.json); parameters
  override it.
#>
param(
  [ValidateSet("Staging", "Live")]
  [string]$Where         = "Staging",
  [string]$Config        = "",
  [string]$Server        = "",
  [string]$User          = "",
  [string]$StagingTarget = "",
  [string]$StagingUnit   = "",
  [string]$LiveTarget    = "",
  [string]$LiveUnit      = "",
  [switch]$DryRun
)
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$log   = Join-Path $here ("rollback-{0}-{1}.log" -f $Where.ToLower(), $stamp)
function Say([string]$message, [string]$color = "Gray") {
  $line = "{0} {1}" -f (Get-Date -Format "HH:mm:ss"), $message
  Write-Host $line -ForegroundColor $color
  Add-Content -Path $log -Value $line
}
$StagingName = "the staging server"
$LiveName    = "the LIVE server"
$ok = $false
try {
  if (-not $Config) { $Config = Join-Path $here "servers.json" }
  if (Test-Path -LiteralPath $Config) {
    $cfg = Get-Content -LiteralPath $Config -Raw | ConvertFrom-Json
    if (-not $Server) { $Server = [string]$cfg.host }
    if (-not $User) { $User = [string]$cfg.user }
    if ($cfg.staging) {
      if (-not $StagingTarget) { $StagingTarget = [string]$cfg.staging.target }
      if (-not $StagingUnit) { $StagingUnit = [string]$cfg.staging.unit }
      if ($cfg.staging.name) { $StagingName = [string]$cfg.staging.name }
    }
    if ($cfg.live) {
      if (-not $LiveTarget) { $LiveTarget = [string]$cfg.live.target }
      if (-not $LiveUnit) { $LiveUnit = [string]$cfg.live.unit }
      if ($cfg.live.name) { $LiveName = [string]$cfg.live.name }
    }
  }
  if ($Where -eq "Live") { $Target = $LiveTarget; $Unit = $LiveUnit; $Name = $LiveName }
  else { $Target = $StagingTarget; $Unit = $StagingUnit; $Name = $StagingName }
  $need = [ordered]@{ "host" = @($Server, '^[A-Za-z0-9.-]+$'); "user" = @($User, '^[A-Za-z0-9._-]+$');
                      "target" = @($Target, '^/[A-Za-z0-9._/-]+$'); "unit" = @($Unit, '^[A-Za-z0-9._@-]+$') }
  $bad = @()
  foreach ($key in $need.Keys) {
    $value = $need[$key][0]
    if (-not $value -or $value -match 'example|your-' -or $value -notmatch $need[$key][1]) { $bad += $key }
  }
  if ($bad.Count -gt 0) {
    throw ("set " + ($bad -join ", ") + " for " + $Where.ToLower() + ": copy servers.example.json to servers.json next to this script and fill in your server, or pass them as parameters")
  }
  Say "Crystal Palace: undo the newest deploy on $Name ($User@$Server, $Target)" "Cyan"
  if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) {
    throw "ssh.exe not found: Windows Settings > System > Optional features > add 'OpenSSH Client'."
  }
  # Undoes the newest deploy that is not undone yet (each undo leaves REVERTED-<time> in its backup),
  # so running it again steps back one more deploy. Found and run as root: the backups are root's.
  # No double quotes inside: Windows PowerShell 5.1 does not escape them for native programs.
  $remote = "sudo sh -c 'B=none; for d in `$(ls -d $Target/.crystal-palace-backup/*/ 2>/dev/null | sort -r); do " +
            "d=`${d%/}; if [ -f `$d/installed.list ] && ! ls `$d/REVERTED-* >/dev/null 2>&1; then B=`$d; break; fi; done; " +
            "if [ `$B = none ]; then echo nothing to undo: every Crystal Palace deploy under $Target is undone already; exit 1; fi; " +
            "echo undoing the deploy backed up in `$B; exec bash `$B/rollback.sh $Target $Unit `$B'"
  Add-Content -Path $log -Value ("remote command: " + $remote)
  if ($DryRun) {
    Write-Host $remote
    Say "dry run: nothing was changed" "Green"
    $ok = $true
    return
  }
  if ($Where -eq "Live") {
    Say "This restarts $Name (anyone connected is dropped)." "Yellow"
    $answer = Read-Host "Type LIVE and press Enter to go on (anything else stops here)"
    if ($answer.Trim().ToUpper() -ne "LIVE") { throw "stopped, nothing changed (you typed '$answer')" }
  }
  Say "type the password for the login, then the same password for sudo" "Yellow"
  # r29: your key when this PC has one the server takes, else the server's password prompt (when it allows passwords)
  $auth = @("-o", "PreferredAuthentications=publickey,keyboard-interactive,password", "-o", "PasswordAuthentication=yes",
            "-o", "KbdInteractiveAuthentication=yes", "-o", "NumberOfPasswordPrompts=3")
  & ssh -t -o StrictHostKeyChecking=accept-new @auth "${User}@${Server}" $remote
  if ($LASTEXITCODE -ne 0) { throw "rollback.sh reported a failure (exit $LASTEXITCODE): read the lines above" }
  $ok = $true
  Say "DONE: $Name is back as it was before the newest Crystal Palace deploy." "Green"
}
catch {
  Say "FAILED: $($_.Exception.Message)" "Red"
}
finally {
  Say "local log: $log   server logs: /var/log/crystal-palace/ on the server"
  if (-not $ok) { exit 1 }
}
