param([string]$Out = "D:\capture\TB371FC-20261216-OpenCode\Gemini-Crosscheck-1216\clipboard-test.txt")
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class MouseOps {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  public static void Click(int x, int y) {
    SetCursorPos(x, y);
    System.Threading.Thread.Sleep(150);
    mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);
  }
}
'@
[MouseOps]::Click(1400, 700)
Start-Sleep -Milliseconds 400
[System.Windows.Forms.SendKeys]::SendWait("^a")
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait("^c")
Start-Sleep -Milliseconds 600
$text = Get-Clipboard -Raw
Set-Content -Path $Out -Value $text -Encoding UTF8
Write-Output ("len=" + $text.Length)
Write-Output ("head=" + $text.Substring(0, [Math]::Min(300, $text.Length)))
