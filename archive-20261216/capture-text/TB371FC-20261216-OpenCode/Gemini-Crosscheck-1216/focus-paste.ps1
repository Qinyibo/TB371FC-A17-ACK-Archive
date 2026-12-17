param(
  [string]$PromptPath = "D:\capture\TB371FC-20261216-OpenCode\Gemini-Crosscheck-1216\gemini-v2-followup-prompt.txt",
  [string]$Out = "D:\capture\TB371FC-20261216-OpenCode\Gemini-Crosscheck-1216\gemini-v2-pasted-2.png",
  [int]$InputX = 1450, [int]$InputY = 920
)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class WinOps5 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  public static void Click(int x, int y) {
    SetCursorPos(x, y); System.Threading.Thread.Sleep(150);
    mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(90);
    mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);
  }
}
'@
$prompt = [System.IO.File]::ReadAllText($PromptPath, [System.Text.Encoding]::UTF8)
Set-Clipboard -Value $prompt
$clip = Get-Clipboard -Raw
Write-Output ("set_clip_chars=" + $prompt.Length + " get_clip_chars=" + $clip.Length)
$h = [IntPtr]21892112
[WinOps5]::ShowWindow($h, 9) | Out-Null
[WinOps5]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 300
[WinOps5]::Click(1400, 15)
Start-Sleep -Milliseconds 300
[WinOps5]::Click($InputX, $InputY)
Start-Sleep -Milliseconds 800
[System.Windows.Forms.SendKeys]::SendWait("^v")
Start-Sleep -Milliseconds 2500
$fg = [WinOps5]::GetForegroundWindow()
Write-Output ("foreground=" + $fg.ToString())
$r = New-Object WinOps5+RECT
[WinOps5]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size $w, $hh))
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output ("saved=" + $Out)
