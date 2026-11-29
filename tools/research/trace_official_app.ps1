# Research helper: runs the official HIKSEMI RGB Software (hid.exe) under gdb and logs every device it
# opens and every SCSI pass-through command it sends (see docs/PROTOCOL.md). Needs gdb (MSYS2 mingw64)
# and asks for admin rights. Close the official app from its tray icon to finish; the log is written to
# trace_captures\hid_trace.log.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$gdb = 'C:\msys64\mingw64\bin\gdb.exe'
$exe = 'C:\Program Files (x86)\HIKSEMI\HIKSEMI RGB Software\hid.exe'
$log = Join-Path $here 'trace_captures\hid_trace.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$script = Join-Path $env:TEMP 'mdr1_trace.gdb'
@"
set pagination off
set confirm off
set breakpoint pending on
handle all nostop noprint pass
python import os; os.environ['TRACE_LOG'] = r'$log'
file "$($exe -replace '\','/')"
tbreak GetCommandLineW
run
source $($here -replace '\','/')/tracer.py
continue
"@ | Set-Content -Encoding ascii $script
Get-Process hid, Gaming -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Process -Verb RunAs -FilePath $gdb -ArgumentList '-batch', '-x', "`"$script`""
