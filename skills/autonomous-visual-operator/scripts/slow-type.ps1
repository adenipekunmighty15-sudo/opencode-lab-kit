param(
    [Parameter(Mandatory=$true)][string]$Text,
    [int]$DelayMs = 30,
    [string]$WindowTitle = '',
    [switch]$Enter,
    [int]$EnterPauseMs = 500,
    [int]$SettleMs = 1000
)

# Streams text character-by-character so an observer can read it, and refuses to
# type at all unless the foreground window matches -WindowTitle.
Add-Type -AssemblyName System.Windows.Forms

$special = @('+','^','%','~','(',')','{','}','[',']')

if ($WindowTitle) {
    Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class AVOSlowTypeFocus {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
}
'@
    function Get-ForegroundTitle {
        $sb = New-Object System.Text.StringBuilder 512
        [void][AVOSlowTypeFocus]::GetWindowText([AVOSlowTypeFocus]::GetForegroundWindow(), $sb, 512)
        return $sb.ToString()
    }
    $ws = New-Object -ComObject WScript.Shell
    [void]$ws.AppActivate($WindowTitle)
    $proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$WindowTitle*" } | Select-Object -First 1
    if ($proc) {
        [void][AVOSlowTypeFocus]::ShowWindow($proc.MainWindowHandle, 3)
        [void][AVOSlowTypeFocus]::SetForegroundWindow($proc.MainWindowHandle)
    }
    Start-Sleep -Milliseconds 350
    if ((Get-ForegroundTitle) -notlike "*$WindowTitle*") {
        [System.Windows.Forms.SendKeys]::SendWait('%')
        Start-Sleep -Milliseconds 350
    }
    $actual = Get-ForegroundTitle
    if ($actual -notlike "*$WindowTitle*") {
        Write-Output "ABORT: Wrong window detected. Nothing was typed. (Expected '$WindowTitle', found '$actual'.)"
        exit 1
    }
    Write-Output "FOCUS VERIFIED: $actual"
}

foreach ($ch in $Text.ToCharArray()) {
    if ($special -contains [string]$ch) {
        [System.Windows.Forms.SendKeys]::SendWait('{' + $ch + '}')
    } else {
        [System.Windows.Forms.SendKeys]::SendWait([string]$ch)
    }
    Start-Sleep -Milliseconds $DelayMs
}

if ($Enter) {
    # Legibility pause so the whole line can be read before execution.
    Start-Sleep -Milliseconds $EnterPauseMs
    [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
    # Post-action settle so output can render and be audited.
    Start-Sleep -Milliseconds $SettleMs
}
