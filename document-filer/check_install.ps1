# Used by the automatic test: is the app installed, running, and does it file a document?
$ErrorActionPreference = 'Stop'
$d = "$env:USERPROFILE\BestQuote-Document-Filer"
Start-Sleep 8
if (Test-Path "$d\data\error.txt") { Get-Content "$d\data\error.txt"; throw "app crashed" }
foreach ($w in 'Desktop', 'Programs', 'Startup') {
    if (!(Test-Path (Join-Path ([Environment]::GetFolderPath($w)) 'BestQuote Document Filer.lnk'))) { throw "no shortcut in $w" }
}
Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' } | Select-Object Name, CommandLine | Format-List
if (!(Get-Process pythonw -ErrorAction SilentlyContinue)) { throw "app is not running" }

New-Item "$d\data\stop.flag" -ItemType File | Out-Null
Start-Sleep 5
if (Get-Process pythonw -ErrorAction SilentlyContinue) { throw "app did not close when asked" }

# Start it from its Startup shortcut, watching a made-up client, and drop a document in.
$c = "$env:TEMP\Clients\Sample, Alex"
foreach ($f in 'Bank Stats', 'Offer', 'Misc') { New-Item "$c\$f" -ItemType Directory -Force | Out-Null }
@{ root = "$env:TEMP\Clients" } | ConvertTo-Json | Set-Content "$d\data\settings.json" -Encoding Ascii
Start-Process (Join-Path ([Environment]::GetFolderPath('Startup')) 'BestQuote Document Filer.lnk')
Start-Sleep 5
Set-Content "$c\letter.txt" "Mortgage Offer. We are pleased to offer you a loan."
Set-Content "$c\hello.txt" "See you at lunch."
Start-Sleep 28
if (Test-Path "$d\data\error.txt") { Get-Content "$d\data\error.txt"; throw "app crashed" }
Get-ChildItem $c -Recurse -File | ForEach-Object { $_.FullName }
if (!(Test-Path "$c\Offer\letter.txt") -or !(Test-Path "$c\Misc\hello.txt")) { throw "documents were not filed" }

# Install again over the running copy, as an update does. Settings and history must survive.
$before = (Get-Process pythonw).Id
cmd /c '"Install Document Filer.bat"'
Start-Sleep 6
$after = (Get-Process pythonw -ErrorAction SilentlyContinue).Id
if (!$after) { throw "app is not running after the update" }
if ($after | Where-Object { $before -contains $_ }) { throw "the old copy is still running" }
if (!(Get-Content "$d\data\settings.json" -Raw).Contains('Clients')) { throw "settings lost" }
if (!(Get-Content "$d\data\history.json" -Raw).Contains('letter.txt')) { throw "history lost" }
"All good, and the update works"
