<#
  Crystal Palace -> your staging server and/or your live server.

    -Where Staging   the staging server only
    -Where Live      the live server only
    -Where Both      staging first, then live -- live only when staging passed every check

  Where the servers are comes from servers.json next to this script (copy servers.example.json; servers.json is
  in .gitignore and never committed). Parameters override it: -Server -User -StagingTarget -StagingUnit
  -LiveTarget -LiveUnit, or -Config <path to another servers.json>.

  Uploads cp-kit.tgz once with YOUR ssh login and runs deploy.sh with sudo for each server.
  You type the password yourself (upload, login, sudo); nothing is stored.
  deploy.sh refuses while players are connected, backs up server.jsonc and any earlier Crystal Palace
  folders, installs crystal_palace_world (the NCWE station package), crystal_palace_casino (r20: the Galleria
  Casino's package), crystal_palace_lights (r24: the accent strip lights' package), crystal_palace_skyport (r28: the round
  Sky Deck, its three docks and arrival checkpoints), crystal_palace_ncart and crystal_palace_xmas (r29: NCART's and
  the Christmas set's packages), crystal_palace_theater (r30: the Holo Opera House's package) and crystal_palace
  (shuttle, Sky Port,
  space sky, sectors, Grand Hotel), validates with --check-config, restarts the server and checks both
  started with no errors. Anything off puts that server back by itself.
  Full log on the server: /var/log/crystal-palace/   Local log: deploy-<where>-<time>.log next to this file.
#>
param(
  [ValidateSet("Staging", "Live", "Both")]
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
$log   = Join-Path $here ("deploy-{0}-{1}.log" -f $Where.ToLower(), $stamp)
function Say([string]$message, [string]$color = "Gray") {
  $line = "{0} {1}" -f (Get-Date -Format "HH:mm:ss"), $message
  Write-Host $line -ForegroundColor $color
  Add-Content -Path $log -Value $line
}
$StagingName = "the staging server"
$LiveName    = "the LIVE server"
$ok = $false
try {
  # ---- where the servers are: servers.json (never committed), parameters win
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
  $need = [ordered]@{ "host" = @($Server, '^[A-Za-z0-9.-]+$'); "user" = @($User, '^[A-Za-z0-9._-]+$') }
  if ($Where -ne "Live") {
    $need["staging.target"] = @($StagingTarget, '^/[A-Za-z0-9._/-]+$'); $need["staging.unit"] = @($StagingUnit, '^[A-Za-z0-9._@-]+$')
  }
  if ($Where -ne "Staging") {
    $need["live.target"] = @($LiveTarget, '^/[A-Za-z0-9._/-]+$'); $need["live.unit"] = @($LiveUnit, '^[A-Za-z0-9._@-]+$')
  }
  $bad = @()
  foreach ($key in $need.Keys) {
    $value = $need[$key][0]
    if (-not $value -or $value -match 'example|your-' -or $value -notmatch $need[$key][1]) { $bad += $key }
  }
  if ($bad.Count -gt 0) {
    throw ("set " + ($bad -join ", ") + ": copy servers.example.json to servers.json next to this script and fill in your server (servers.json is never committed), or pass them as parameters")
  }
  $names = @{ Staging = $StagingName; Live = $LiveName; Both = "$StagingName, then $LiveName" }
  Say ("Crystal Palace -> {0} ({1}@{2})" -f $names[$Where], $User, $Server) "Cyan"
  if ($Where -ne "Live") { Say "  staging: $StagingTarget ($StagingUnit)" }
  if ($Where -ne "Staging") { Say "  live   : $LiveTarget ($LiveUnit)" }
  foreach ($tool in "ssh", "scp") {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
      throw "$tool.exe not found: Windows Settings > System > Optional features > add 'OpenSSH Client'."
    }
  }
  $payload  = Join-Path $here "cp-kit.tgz"
  $expected = ((Get-Content (Join-Path $here "cp-kit.tgz.sha256") -Raw).Trim() -split '\s+')[0].ToLower()
  $actual   = (Get-FileHash $payload -Algorithm SHA256).Hash.ToLower()
  if ($actual -ne $expected) { throw "kit checksum mismatch ($actual, expected $expected): copy the kit folder again" }
  Say "kit ok: sha256 $actual"

  # The remote command. No double quotes inside: Windows PowerShell 5.1 does not escape them for native programs.
  $kdir  = "/tmp/cp-kit"
  $prep  = "set -e; rm -rf $kdir; mkdir -p $kdir; tar -xzf /tmp/cp-kit.tgz -C $kdir; "
  $stage = "echo; echo == staging: $StagingTarget ==; sudo bash $kdir/deploy.sh '$StagingTarget' '$StagingUnit'; "
  $live  = "echo; echo == LIVE: $LiveTarget ==; sudo bash $kdir/deploy.sh '$LiveTarget' '$LiveUnit'; "
  $clean = "rm -rf $kdir; echo == all done =="
  if ($Where -eq "Staging") { $remote = $prep + $stage + $clean }
  elseif ($Where -eq "Live") { $remote = $prep + $live + $clean }
  else { $remote = $prep + $stage + $live + $clean }
  Add-Content -Path $log -Value ("remote command: " + $remote)
  if ($DryRun) {
    Write-Host $remote
    Say "dry run: nothing was uploaded or changed" "Green"
    $ok = $true
    return
  }

  if ($Where -ne "Staging") {
    Say "This restarts $LiveName. deploy.sh refuses while anyone is connected, and puts the server back by itself if any check fails." "Yellow"
    $answer = Read-Host "Type LIVE and press Enter to go on (anything else stops here)"
    if ($answer.Trim().ToUpper() -ne "LIVE") { throw "stopped before anything was uploaded (you typed '$answer')" }
    Say "confirmed: LIVE"
  }

  Say "1/2 upload: log in to $User@$Server -- type the server's password when it asks (a loaded SSH key logs in without asking)" "Yellow"
  # r29: your key when this PC has one the server takes, else the server's password prompt (when the server allows
  # password logins) -- set here so an ssh config that turns passwords off for this host does not stop the prompt
  $auth = @("-o", "PreferredAuthentications=publickey,keyboard-interactive,password", "-o", "PasswordAuthentication=yes",
            "-o", "KbdInteractiveAuthentication=yes", "-o", "NumberOfPasswordPrompts=3")
  & scp -o StrictHostKeyChecking=accept-new @auth "$payload" "${User}@${Server}:/tmp/cp-kit.tgz"
  if ($LASTEXITCODE -ne 0) {
    if ($LASTEXITCODE -eq 255) {
      Say "The server did not let this PC log in. Nothing was uploaded or changed." "Red"
      Say "If it said  Permission denied (publickey)  without asking for a password, the server takes SSH keys only: load the key that logs you in (ssh-add), then run this again." "Red"
    }
    throw "upload failed (scp exit $LASTEXITCODE)"
  }
  Say "uploaded to /tmp/cp-kit.tgz"

  Say "2/2 deploy: log in again (the same password), then your sudo password on the server (1-3 minutes per server)" "Yellow"
  & ssh -t -o StrictHostKeyChecking=accept-new @auth "${User}@${Server}" $remote
  if ($LASTEXITCODE -ne 0) {
    throw "deploy.sh reported a failure (exit $LASTEXITCODE): read the lines above -- the server that failed was put back; with -Where Both, live is only touched after staging passed"
  }
  $ok = $true
  Say ("DONE: {0} has the Crystal Palace." -f $names[$Where]) "Green"
  Say "Restart your game (the launcher fetches the station package), join, type /shuttle at the NCX Spaceport gate; /room on the station for the Grand Hotel (operators: /cp_go)" "Green"
  if ($Where -eq "Staging") { Say "Undo: Rollback-CrystalPalace-Staging.bat" "Green" }
  elseif ($Where -eq "Live") { Say "Undo: Rollback-CrystalPalace-Live.bat" "Green" }
  else { Say "Undo: Rollback-CrystalPalace-Live.bat and/or Rollback-CrystalPalace-Staging.bat" "Green" }
}
catch {
  Say "FAILED: $($_.Exception.Message)" "Red"
}
finally {
  Say "local log: $log   server logs: /var/log/crystal-palace/ on the server"
  if (-not $ok) { exit 1 }
}
