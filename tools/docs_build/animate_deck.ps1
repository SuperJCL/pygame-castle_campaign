<#
Add the click-by-click animations, the embedded videos and the slide transitions to the presentation
with Microsoft PowerPoint, so that all of them are PowerPoint's own (native Fade entrances and
line-colour emphasis, embedded H.264 videos). build_deck.js runs this after writing the slides:

  powershell -NoProfile -ExecutionPolicy Bypass -File tools/docs_build/animate_deck.ps1 -Pptx <deck.pptx> -Plan <plan.json>

The plan (written by build_deck.js from presentation_script.json) gives, per slide:
  groups  reveal groups: name -> the shapes to group (one PowerPoint group each)
  media   videos: file, poster picture, the picture they cover, loop or not
  clicks  in order: the groups or shapes the click shows (Fade, 0.4 s, all together), a panel to
          highlight (gold border; the previous highlight goes back to the panel colour) and a video
          to start with the click. A video that no click starts plays by itself when the slide opens.
Every video is embedded (not linked), muted, and has no click-to-pause trigger, so a mouse click on
it moves the talk on like anywhere else. Every slide gets the same short transition (Fade, 0.4 s) and
advances only on a click.

The deck is saved in place. Then the timeline of every slide is read back and compared with the plan
(number of clicks, the first shape of every click, video settings); exit code 1 if anything differs.
Needs Windows with PowerPoint (tested with PowerPoint 2021, version 16.0).
#>
param(
    [Parameter(Mandatory = $true)][string]$Pptx,
    [Parameter(Mandatory = $true)][string]$Plan
)
$ErrorActionPreference = "Stop"
trap { Write-Host ("animate_deck.ps1 failed at line {0}: {1}" -f $_.InvocationInfo.ScriptLineNumber, $_.InvocationInfo.Line.Trim()); break }
$Pptx = [IO.Path]::GetFullPath($Pptx)
$spec = Get-Content -Raw -Encoding UTF8 $Plan | ConvertFrom-Json   # (not $plan: PowerShell names ignore case)
if (-not $spec.slides -or @($spec.slides).Count -eq 0) { throw "no slides in $Plan" }

# PowerPoint constants (Microsoft.Office.Interop.PowerPoint)
$FADE = 10; $LINE_COLOR = 60; $MEDIA_PLAY = 83                       # MsoAnimEffect
$ON_CLICK = 1; $WITH_PREVIOUS = 2                                    # MsoAnimTriggerType
# Highlight colours from the plan (the theme's accent1 gold and accent4 panel border), as Office RGB (0xBBGGRR).
function ConvertTo-OfficeRgb([string]$hex) { [Convert]::ToInt32($hex.Substring(4, 2) + $hex.Substring(2, 2) + $hex.Substring(0, 2), 16) }
$HIGHLIGHT_RGB = ConvertTo-OfficeRgb $spec.colors.highlight
$NORMAL_RGB = ConvertTo-OfficeRgb $spec.colors.normal
$TRANSITION_FADE = 3849                                              # ppEffectFadeSmoothly
$ENTRANCE_SECONDS = 0.4; $HIGHLIGHT_SECONDS = 0.3; $TRANSITION_SECONDS = 0.4

function Add-Effect($seq, $shape, $type, $trigger, $seconds) {
    $effect = $seq.AddEffect($shape, $type, 0, $trigger)
    $effect.Timing.Duration = $seconds
    return $effect
}

$app = New-Object -ComObject PowerPoint.Application
$problems = New-Object System.Collections.Generic.List[string]
try {
    $deck = $app.Presentations.Open($Pptx, $false, $false, $false)  # read-write, no window
    foreach ($sp in $spec.slides) {
        $slide = $deck.Slides.Item([int]$sp.slide)
        $seq = $slide.TimeLine.MainSequence
        $target = @{}

        # 1. Videos first: PowerPoint's play settings rebuild the slide's timeline.
        $mediaEffects = @{}
        foreach ($m in $sp.media) {
            $under = $slide.Shapes.Item($m.over)
            $video = $slide.Shapes.AddMediaObject2($m.file, 0, -1, $under.Left, $under.Top, $under.Width, $under.Height)
            $video.Name = $m.name
            $video.AlternativeText = $m.alt
            $video.MediaFormat.SetDisplayPictureFromFile($m.poster)
            $play = $video.AnimationSettings.PlaySettings
            $play.PlayOnEntry = -1
            $play.LoopUntilStopped = $(if ($m.loop) { -1 } else { 0 })
            $play.HideWhileNotPlaying = 0
            $play.RewindMovie = 0
            $video.MediaFormat.Muted = $true
            $video.MediaFormat.Volume = 0
            foreach ($i in 1..$slide.TimeLine.InteractiveSequences.Count) {
                if ($i -gt $slide.TimeLine.InteractiveSequences.Count) { break }
                $interactive = $slide.TimeLine.InteractiveSequences.Item($i)
                while ($interactive.Count -gt 0) { $interactive.Item(1).Delete() }
            }
            for ($i = 1; $i -le $seq.Count; $i++) {
                $e = $seq.Item($i)
                if ($e.EffectType -eq $MEDIA_PLAY -and $e.Shape.Name -eq $m.name) { $mediaEffects[$m.name] = $e }
            }
            if (-not $mediaEffects.ContainsKey($m.name)) { throw "no play effect for $($m.name)" }
            $target[$m.name] = $video
        }

        # 2. Reveal groups.
        foreach ($g in $sp.groups.PSObject.Properties) {
            $names = [object[]]@($g.Value)
            if ($names.Count -eq 1) {
                $target[$g.Name] = $slide.Shapes.Item($names[0])
            } else {
                $group = $slide.Shapes.Range($names).Group()
                $group.Name = $g.Name
                $target[$g.Name] = $group
            }
        }
        function Get-Target($name) {
            if ($target.ContainsKey($name)) { return $target[$name] }
            return $slide.Shapes.Item($name)
        }

        # 3. Clicks. Videos without a click start by themselves (first, with the slide).
        $started = @{}
        foreach ($c in $sp.clicks) { if ($c.play) { $started[$c.play] = $true } }
        foreach ($m in $sp.media) {
            if (-not $started.ContainsKey($m.name)) {
                $mediaEffects[$m.name].MoveTo(1)
                $mediaEffects[$m.name].Timing.TriggerType = $WITH_PREVIOUS
            }
        }
        $highlighted = $null
        foreach ($c in $sp.clicks) {
            $last = $null
            $trigger = $ON_CLICK
            foreach ($name in $c.show) {
                $last = Add-Effect $seq (Get-Target $name) $FADE $trigger $ENTRANCE_SECONDS
                $trigger = $WITH_PREVIOUS
            }
            if ($c.highlight) {
                $on = Add-Effect $seq (Get-Target $c.highlight) $LINE_COLOR $WITH_PREVIOUS $HIGHLIGHT_SECONDS
                $on.EffectParameters.Color2.RGB = $HIGHLIGHT_RGB
                $last = $on
                if ($highlighted) {
                    $off = Add-Effect $seq (Get-Target $highlighted) $LINE_COLOR $WITH_PREVIOUS $HIGHLIGHT_SECONDS
                    $off.EffectParameters.Color2.RGB = $NORMAL_RGB
                    $last = $off
                }
                $highlighted = $c.highlight
            }
            if ($c.play) {
                $playEffect = $mediaEffects[$c.play]
                $playEffect.MoveAfter($last)
                $playEffect.Timing.TriggerType = $WITH_PREVIOUS
            }
        }

        # 4. The same short transition everywhere; advance on a click only.
        $t = $slide.SlideShowTransition
        $t.EntryEffect = $TRANSITION_FADE
        $t.Duration = $TRANSITION_SECONDS
        $t.AdvanceOnClick = -1
        $t.AdvanceOnTime = 0
    }
    $deck.Save()

    # 5. Read every timeline back and compare it with the plan.
    "{0,-5} {1,-6} {2,-28} {3}" -f "slide", "click", "cue", "effects (W = with previous)"
    foreach ($sp in $spec.slides) {
        $slide = $deck.Slides.Item([int]$sp.slide)
        $seq = $slide.TimeLine.MainSequence
        $clicks = @(); $current = $null
        for ($i = 1; $i -le $seq.Count; $i++) {
            $e = $seq.Item($i)
            $kind = switch ($e.EffectType) { $FADE { "Fade" } $LINE_COLOR { "LineColour" } $MEDIA_PLAY { "Play" } default { "type $($e.EffectType)" } }
            $entry = "$kind '$($e.Shape.Name)'"
            if ($e.Timing.TriggerType -eq $ON_CLICK) {
                $current = New-Object System.Collections.Generic.List[string]
                $clicks += , $current
                $current.Add($entry)
            } elseif ($null -eq $current) {
                "{0,-5} {1,-6} {2,-28} {3}" -f $sp.slide, "auto", "(when the slide opens)", "W $entry"
            } else {
                $current.Add("W $entry")
            }
        }
        $planned = @($sp.clicks)
        if ($clicks.Count -ne $planned.Count) { $problems.Add("slide $($sp.slide): $($clicks.Count) clicks, plan has $($planned.Count)") }
        for ($k = 0; $k -lt $clicks.Count; $k++) {
            $cue = if ($k -lt $planned.Count) { $planned[$k].cue } else { "?" }
            "{0,-5} {1,-6} {2,-28} {3}" -f $sp.slide, ($k + 1), $cue, ($clicks[$k] -join "; ")
            if ($k -lt $planned.Count) {
                $first = $planned[$k].show[0]
                $group = $sp.groups.PSObject.Properties[$first]
                if ($group -and @($group.Value).Count -eq 1) { $first = @($group.Value)[0] }   # a one-shape group is that shape
                if ($clicks[$k][0] -notlike "*'$first'") {
                    $problems.Add("slide $($sp.slide) click $($k + 1): starts with $($clicks[$k][0]), plan: $first")
                }
            }
        }
        foreach ($m in $sp.media) {
            $video = $slide.Shapes.Item($m.name)
            $loop = $video.AnimationSettings.PlaySettings.LoopUntilStopped
            "{0,-5} video  {1}: embedded {2}, muted {3}, volume {4}, loop {5}, interactive triggers {6}" -f $sp.slide, $m.name,
                ($video.MediaFormat.IsEmbedded), $video.MediaFormat.Muted, $video.MediaFormat.Volume, ($loop -ne 0),
                ($slide.TimeLine.InteractiveSequences | ForEach-Object { $_.Count } | Measure-Object -Sum).Sum
            if (-not $video.MediaFormat.IsEmbedded) { $problems.Add("slide $($sp.slide): $($m.name) is not embedded") }
            if (-not $video.MediaFormat.Muted) { $problems.Add("slide $($sp.slide): $($m.name) is not muted") }
            if (($loop -ne 0) -ne [bool]$m.loop) { $problems.Add("slide $($sp.slide): $($m.name) loop setting differs") }
        }
    }
    $deck.Close()
} finally {
    if ($app.Presentations.Count -eq 0) { $app.Quit() }
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
if ($problems.Count) {
    "PROBLEMS:"; $problems | ForEach-Object { "  $_" }
    exit 1
}
"animated: $Pptx"
