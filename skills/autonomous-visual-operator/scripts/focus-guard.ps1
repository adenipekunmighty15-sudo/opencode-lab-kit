param(
    [Parameter(Mandatory=$true)][string]$ExpectedTitle,
    [switch]$Focus,
    [int]$Attempts = 3
)

# Reads the real foreground window title and, with -Focus, safely activates the
# expected window before any keystrokes are sent. Exits 1 on mismatch.
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class AVOFocusGuard {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
}
'@

function Get-ForegroundTitle {
    $sb = New-Object System.Text.StringBuilder 512
    [void][AVOFocusGuard]::GetWindowText([AVOFocusGuard]::GetForegroundWindow(), $sb, 512)
    return $sb.ToString()
}

if ($Focus) {
    $proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$ExpectedTitle*" } | Select-Object -First 1
    if (-not $proc) {
        Write-Output "ABORT: Wrong window detected. Nothing was typed. (Could not find a window named '$ExpectedTitle'.)"
        exit 1
    }
    Add-Type -AssemblyName System.Windows.Forms
    for ($i = 1; $i -le $Attempts; $i++) {
        [void][AVOFocusGuard]::ShowWindow($proc.MainWindowHandle, 3)  # SW_MAXIMIZE
        [void][AVOFocusGuard]::SetForegroundWindow($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 350
        if ((Get-ForegroundTitle) -like "*$ExpectedTitle*") { break }
        # Windows blocks SetForegroundWindow from background processes; a harmless
        # Alt keypress allows the pending activation to complete.
        [System.Windows.Forms.SendKeys]::SendWait('%')
        Start-Sleep -Milliseconds 350
    }
}

$actual = Get-ForegroundTitle
if ($actual -like "*$ExpectedTitle*") {
    Write-Output "FOCUS OK: $actual"
    exit 0
} else {
    Write-Output "ABORT: Wrong window detected. Nothing was typed. (Expected '$ExpectedTitle', found '$actual'.)"
    exit 1
}
