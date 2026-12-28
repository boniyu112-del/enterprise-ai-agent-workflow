param(
    [string]$InputWav,
    [switch]$Demo,
    [string]$WebhookUrl = "http://localhost:5678/webhook-test/voice-assistant"
)

$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Speech

$uri = [uri]$WebhookUrl

if (
    $uri.Scheme -ne "http" -or
    $uri.Host -notin @("localhost", "127.0.0.1") -or
    $uri.Port -notin @(5678, 5679, 18083) -or
    $uri.AbsolutePath -notin @(
        "/webhook-test/voice-assistant",
        "/webhook/voice-assistant"
    )
) {
    throw "Only the configured local voice webhook is allowed"
}

if (($Demo -and $InputWav) -or (-not $Demo -and -not $InputWav)) {
    throw "Choose either -Demo or -InputWav"
}

$runDir = Join-Path $env:TEMP ("voice_ai_" + [guid]::NewGuid().ToString("N"))

New-Item -ItemType Directory -Path $runDir | Out-Null

function New-VoiceFile {
    param(
        [string]$Text,
        [string]$Path
    )

    $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer

    try {
        $voice.SelectVoice("Microsoft Zira Desktop")
        $voice.SetOutputToWaveFile($Path)
        $voice.Speak($Text)
    }
    finally {
        $voice.Dispose()
    }
}

if ($Demo) {
    $InputWav = Join-Path $runDir "question.wav"

    New-VoiceFile `
        -Text "Find the recovery checklist in our company knowledge base." `
        -Path $InputWav
}

if (-not (Test-Path -LiteralPath $InputWav -PathType Leaf)) {
    throw "Input WAV file not found"
}

$InputWav = (Resolve-Path -LiteralPath $InputWav).Path

Write-Host "===== 1. Speech Recognition ====="

$culture = [System.Globalization.CultureInfo]::GetCultureInfo("en-US")

$recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine -ArgumentList $culture

try {
    $recognizer.LoadGrammar(
        (New-Object System.Speech.Recognition.DictationGrammar)
    )

    $recognizer.SetInputToWaveFile($InputWav)
    $result = $recognizer.Recognize()
}
finally {
    $recognizer.Dispose()
}

if (-not $result -or [string]::IsNullOrWhiteSpace($result.Text)) {
    throw "Speech recognition returned no text"
}

Write-Host "Question: $($result.Text)"
Write-Host "Confidence: $($result.Confidence)"

Write-Host "===== 2. AI Agent Request ====="

$body = @{
    question = $result.Text
} | ConvertTo-Json -Compress

$reply = Invoke-RestMethod `
    -Uri $WebhookUrl `
    -Method Post `
    -ContentType "application/json; charset=utf-8" `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) `
    -TimeoutSec 240

if ($reply.status -notin @(
    "ok",
    "no_match",
    "tool_call_rejected",
    "retrieval_error",
    "generation_incomplete"
)) {
    throw "Unexpected AI response status"
}

if ([string]::IsNullOrWhiteSpace($reply.answer)) {
    throw "No AI answer received"
}

Write-Host "Status: $($reply.status)"
Write-Host "Answer: $($reply.answer)"

Write-Host "===== 3. Text to Speech ====="

$answerWav = Join-Path $runDir "answer.wav"

New-VoiceFile -Text $reply.answer -Path $answerWav

Write-Host "===== 4. Audio Playback ====="

$player = New-Object System.Media.SoundPlayer($answerWav)

try {
    $player.PlaySync()
}
finally {
    $player.Dispose()
}

Get-Item $answerWav | Select-Object Name, Length

Write-Host "Audio saved: $answerWav"
Write-Host "===== VOICE ASSISTANT COMPLETED ====="
