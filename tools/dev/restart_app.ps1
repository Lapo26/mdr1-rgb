# Development helper (run elevated): stop running MDR1 RGB copies and start the one in this folder.
$root = Resolve-Path (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) '..\..')
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -match 'mdr1_rgb\.py|run\.pyw' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep -Seconds 1
$pyw = Join-Path (Split-Path -Parent (Get-Command python.exe).Source) 'pythonw.exe'
Start-Process -FilePath $pyw -ArgumentList "`"$root\run.pyw`"" -WorkingDirectory $root
