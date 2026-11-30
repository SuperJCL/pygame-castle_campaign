<#
Play the presentation in PowerPoint's Slide Show, as a presenter would, and check what happens.

  powershell -NoProfile -ExecutionPolicy Bypass -File tools/docs_build/check_slideshow.ps1 [-Pptx <deck.pptx>] [-OutDir <folder>]

The deck is first copied alone into an empty temporary folder (so it can need no other file), then shown
in a Slide Show window. Starting on Slide 1 it presses "next" (what a click, Space or a remote does) until
the end of the show and checks, after every press:
  - on each slide, the number of clicks PowerPoint reports equals the number of [CLICK - ...] cues in
    the slide's speaker notes, every press moves one click on, and the press after the last click goes
    to the next slide (nothing advances by itself: each state is re-read after a pause);
  - videos: Slide 1's video plays by itself when the slide opens, is muted and loops (its position
    wraps round); Slide 4's video has not started before the "Projectile Physics" click and plays
    after it.
Every state of the Slide Show window is captured into <OutDir>/slide<N>_<click>.png, and
<OutDir>/click_states.png puts them on one sheet, one row per slide, labelled with the cues.
The captures come from PowerPoint's own window (PrintWindow), never from the screen, so nothing else on
the screen is recorded. Default OutDir: a folder in %TEMP%. The Slide Show window opens for about a minute.
Exit code 1 if a check fails. Needs Windows with PowerPoint (tested with PowerPoint 2021, 16.0).
#>
param(
    [string]$Pptx = "",
    [string]$OutDir = ""
)
$ErrorActionPreference = "Stop"
trap { Write-Host ("check_slideshow.ps1 failed at line {0}: {1}" -f $_.InvocationInfo.ScriptLineNumber, $_.InvocationInfo.Line.Trim()); break }
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
if (-not $Pptx) { $Pptx = Join-Path $root "docs\presentation\Castle_Siege_Presentation.pptx" }
if (-not $OutDir) { $OutDir = Join-Path $env:TEMP "castle-slideshow-check" }
$Pptx = [IO.Path]::GetFullPath($Pptx)
New-Item -ItemType Directory -Force $OutDir | Out-Null
$OutDir = (Resolve-Path $OutDir).Path

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class Win {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern IntPtr FindWindow(string cls, string title);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr parent, EnumProc f, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    static string ClassOf(IntPtr h) { var c = new System.Text.StringBuilder(256); GetClassName(h, c, 256); return c.ToString(); }
    // Visible top-level windows of one class (PowerPoint's frames are "PPTFrameClass").
    public static System.Collections.Generic.List<IntPtr> Frames(string cls) {
        var r = new System.Collections.Generic.List<IntPtr>();
        EnumWindows((h, l) => { if (IsWindowVisible(h) && ClassOf(h) == cls) r.Add(h); return true; }, IntPtr.Zero);
        return r;
    }
    // The first visible child window of one class, or the window itself.
    public static IntPtr Child(IntPtr parent, string cls) {
        IntPtr found = IntPtr.Zero;
        EnumChildWindows(parent, (h, l) => { if (IsWindowVisible(h) && ClassOf(h) == cls) { found = h; return false; } return true; }, IntPtr.Zero);
        return found == IntPtr.Zero ? parent : found;
    }
}
"@
[Win]::SetProcessDPIAware() | Out-Null

$work = Join-Path $env:TEMP ("castle-show-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory $work | Out-Null
$copy = Join-Path $work "Castle_Siege_Presentation.pptx"
Copy-Item $Pptx $copy

$problems = New-Object System.Collections.Generic.List[string]
$CUE = "\[CLICK " + [char]0x2014 + " ([^\]]+)\]"         # [CLICK <em dash> cue] (this file stays ASCII)
$shots = New-Object System.Collections.Generic.List[object]
function Note($text) { Write-Host $text }
function Retry([scriptblock]$call) {
    # PowerPoint rejects calls while it is busy (RPC_E_CALL_REJECTED): wait and try again, up to 15 s.
    for ($try = 0; ; $try++) {
        try { return & $call } catch [System.Runtime.InteropServices.COMException] {
            if ($_.Exception.HResult -ne -2147418111 -or $try -ge 60) { throw }
            Start-Sleep -Milliseconds 250
        }
    }
}
function Fail($text) { $problems.Add($text); Write-Host "  PROBLEM: $text" }

$app = New-Object -ComObject PowerPoint.Application
try {
    $deck = $app.Presentations.Open($copy, -1, 0, -1)                 # read-only, with a window
    $count = $deck.Slides.Count
    $cues = @{}
    for ($i = 1; $i -le $count; $i++) {
        $notes = $deck.Slides.Item($i).NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text
        $cues[$i] = @([regex]::Matches($notes, $CUE) | ForEach-Object { $_.Groups[1].Value })
    }
    $set = $deck.SlideShowSettings
    $set.ShowType = 2                                                # in a window
    $set.AdvanceMode = 1                                             # manual: ignore any timings
    $set.LoopUntilStopped = 0
    $framesBefore = @([Win]::Frames("PPTFrameClass"))
    $win = $set.Run()
    Start-Sleep -Milliseconds 1500
    Retry { $win.Left = 0; $win.Top = 0; $win.Width = 960; $win.Height = 580 }
    Start-Sleep -Milliseconds 500
    # A Slide Show in a window is a new PowerPoint frame window (its title is localised); the slide
    # itself is drawn in its "screenClass" child.
    $frame = @([Win]::Frames("PPTFrameClass") | Where-Object { $framesBefore -notcontains $_ })
    if ($frame.Count -ne 1) { throw "Slide Show window not found ($($frame.Count) new PowerPoint windows)" }
    $hwnd = [Win]::Child($frame[0], "screenClass")
    $view = Retry { $win.View }

    function Capture($slide, $click) {
        # PrintWindow asks the Slide Show window to draw itself into the bitmap: only PowerPoint's own
        # window is captured, even if another window covers it, and the focus is not taken away.
        Start-Sleep -Milliseconds 150
        $r = New-Object Win+RECT; [Win]::GetClientRect($hwnd, [ref]$r) | Out-Null
        $bmp = New-Object System.Drawing.Bitmap ([int]($r.Right - $r.Left)), ([int]($r.Bottom - $r.Top))
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $dc = $g.GetHdc()
        $ok = [Win]::PrintWindow($hwnd, $dc, 3)                      # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        $g.ReleaseHdc($dc)
        $g.Dispose()
        if (-not $ok) { Fail "slide $slide click ${click}: the window could not be captured" }
        $file = Join-Path $OutDir ("slide{0}_{1}.png" -f $slide, $click)
        $bmp.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
        $shots.Add([pscustomobject]@{ Slide = $slide; Click = $click; File = $file })
    }
    function Position($name) { return Retry { $view.Player($name).CurrentPosition } }

    Retry { $view.GotoSlide(1) }
    Start-Sleep -Milliseconds 1200
    $presses = 0
    for ($slide = 1; $slide -le $count; $slide++) {
        if ($view.Slide.SlideIndex -ne $slide) { Fail "expected slide $slide, the show is on slide $($view.Slide.SlideIndex)"; break }
        $expected = $cues[$slide].Count
        $clicks = $view.GetClickCount()
        Note ("slide {0}: {1} clicks in PowerPoint, {2} cues in the notes" -f $slide, $clicks, $expected)
        if ($clicks -ne $expected) { Fail "slide ${slide}: $clicks clicks, but $expected cues" }
        Start-Sleep -Milliseconds 800                                # nothing may advance by itself
        if ($view.GetClickIndex() -ne 0) { Fail "slide ${slide}: click index $($view.GetClickIndex()) before any click" }
        Capture $slide 0

        if ($slide -eq 1) {                                          # the video starts by itself and loops
            $format = $deck.Slides.Item(1).Shapes.Item("Gameplay video").MediaFormat
            Note ("  video: muted {0}, volume {1}, embedded {2}" -f $format.Muted, $format.Volume, $format.IsEmbedded)
            $samples = @()
            for ($t = 0; $t -lt 18; $t++) { $samples += Position "Gameplay video"; Start-Sleep -Milliseconds 500 }
            $wraps = 0; for ($t = 1; $t -lt $samples.Count; $t++) { if ($samples[$t] -lt $samples[$t - 1]) { $wraps++ } }
            Note ("  video positions (ms, every 0.5 s): {0}" -f ($samples -join " "))
            if (($samples | Measure-Object -Maximum).Maximum -le 0) { Fail "slide 1: the video did not play" }
            if ($wraps -lt 1) { Fail "slide 1: the video did not loop within 9 s" }
            if (-not $format.Muted -or -not $format.IsEmbedded) { Fail "slide 1: the video is not muted and embedded" }
        }
        for ($k = 1; $k -le $clicks; $k++) {
            if ($slide -eq 4 -and $k -eq 3) {
                $before = Position "Triple Volley video"
                Note "  Triple Volley video before click 3: position $before ms"
                if ($before -gt 0) { Fail "slide 4: the video started before the Projectile Physics click" }
            }
            Retry { $view.Next() }; $presses++
            Start-Sleep -Milliseconds 900                            # the 0.4 s fades have finished
            $index = $view.GetClickIndex()
            if ($view.Slide.SlideIndex -ne $slide -or $index -ne $k) { Fail "slide $slide press ${k}: slide $($view.Slide.SlideIndex), click $index" }
            Note ("  click {0} ({1}): click index {2}" -f $k, $cues[$slide][$k - 1], $index)
            Capture $slide $k
            if ($slide -eq 4 -and $k -eq 3) {
                $a = Position "Triple Volley video"; Start-Sleep -Milliseconds 600; $b = Position "Triple Volley video"
                Note "  Triple Volley video after click 3: $a ms, then $b ms"
                if ($b -le $a) { Fail "slide 4: the video is not playing after the Projectile Physics click" }
            }
        }
        Retry { $view.Next() }; $presses++                           # to the next slide (or the end)
        Start-Sleep -Milliseconds 1200                               # the 0.4 s transition
    }
    $state = $view.State
    Note ("after {0} presses: Slide Show state {1} (5 = done, the black end screen)" -f $presses, $state)
    if ($state -ne 5) { Fail "the show did not end after the last click of the last slide" }
    $view.Exit()
    $deck.Close()
} finally {
    foreach ($w in @($app.SlideShowWindows)) { try { if ($w.Presentation.FullName -eq $copy) { $w.View.Exit() } } catch {} }
    foreach ($p in @($app.Presentations)) { try { if ($p.FullName -eq $copy) { $p.Close() } } catch {} }
    if ($app.Presentations.Count -eq 0) { $app.Quit() }
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
    Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
}

# One sheet: a row per slide, a column per click state, labelled with the cue.
$tw = 384; $th = 0; $label = 22; $gap = 8
$first = [System.Drawing.Image]::FromFile($shots[0].File); $th = [int]($tw * $first.Height / $first.Width); $first.Dispose()
$cols = [int]($shots | Group-Object Slide | ForEach-Object { $_.Count } | Measure-Object -Maximum).Maximum
$rows = [int]@($shots | Select-Object -ExpandProperty Slide -Unique).Count
$sheet = New-Object System.Drawing.Bitmap ([int]($gap + $cols * ($tw + $gap))), ([int]($gap + $rows * ($th + $label + $gap)))
$g = [System.Drawing.Graphics]::FromImage($sheet)
$g.Clear([System.Drawing.Color]::FromArgb(40, 40, 40))
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font = New-Object System.Drawing.Font "Segoe UI", 10
foreach ($s in $shots) {
    $x = $gap + $s.Click * ($tw + $gap); $y = $gap + ($s.Slide - 1) * ($th + $label + $gap)
    $img = [System.Drawing.Image]::FromFile($s.File); $g.DrawImage($img, $x, $y, $tw, $th); $img.Dispose()
    $text = if ($s.Click -eq 0) { "Slide {0}: opened" -f $s.Slide } else { "{0}.{1} {2}" -f $s.Slide, $s.Click, $cues[$s.Slide][$s.Click - 1] }
    $g.DrawString($text, $font, [System.Drawing.Brushes]::White, $x, $y + $th + 2)
}
$g.Dispose()
$sheetFile = Join-Path $OutDir "click_states.png"
$sheet.Save($sheetFile, [System.Drawing.Imaging.ImageFormat]::Png); $sheet.Dispose()
Note "captures: $OutDir ($($shots.Count) states); sheet: $sheetFile"
if ($problems.Count) { "PROBLEMS:"; $problems | ForEach-Object { "  $_" }; exit 1 }
"Slide Show check passed"
