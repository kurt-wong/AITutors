param(
    [Parameter(Mandatory = $true)][string]$InputDir,
    [Parameter(Mandatory = $true)][string]$OutputFile,
    [int[]]$Pages = @()
)

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}

[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { throw "Windows OCR engine unavailable" }

$records = New-Object System.Collections.Generic.List[object]
$files = Get-ChildItem -LiteralPath $InputDir -Filter 'p*.png' | Sort-Object Name
foreach ($file in $files) {
    if ($Pages.Count -gt 0) {
        $num = [int]($file.BaseName.Substring(1))
        if ($Pages -notcontains $num) { continue }
    }
    $storage = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($file.FullName)) ([Windows.Storage.StorageFile])
    $stream = Await ($storage.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = New-Object System.Collections.Generic.List[object]
    foreach ($line in $result.Lines) {
        $words = @($line.Words)
        $rect = $words[0].BoundingRect
        $x = [double]$rect.X; $y = [double]$rect.Y
        $w = [double]$rect.Width; $h = [double]$rect.Height
        $lines.Add([ordered]@{
            text = $line.Text
            bbox = @([math]::Round($x, 1), [math]::Round($y, 1), [math]::Round(($x + $w), 1), [math]::Round(($y + $h), 1))
        })
    }
    $records.Add([ordered]@{
        page = [int]($file.BaseName.Substring(1))
        width = $bitmap.PixelWidth
        height = $bitmap.PixelHeight
        lines = $lines
    })
    $stream.Dispose()
}

$json = $records | ConvertTo-Json -Depth 8
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($OutputFile, $json, $utf8)
Write-Output ("pages=" + $records.Count + " output=" + $OutputFile)
