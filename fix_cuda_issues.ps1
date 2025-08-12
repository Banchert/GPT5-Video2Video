Write-Host "Fixing CUDA issues by forcing CPU usage..." -ForegroundColor Green
Write-Host ""

# Create .env file to force CPU usage
$envContent = @"
# Force CPU usage to avoid CUDA errors
DEVICE=cpu

# Other configurations
TARGET_LANGUAGE=th
TRANSLATION_BACKEND=openai
TTS_ENGINE=edge
EDGE_TTS_VOICE_DEFAULT=th-TH-NiwatNeural
"@

$envContent | Out-File -FilePath ".env" -Encoding UTF8

Write-Host ".env file created successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Now you can run your application without CUDA errors." -ForegroundColor Yellow
Write-Host "The system will use CPU instead of GPU." -ForegroundColor Yellow
Write-Host ""
Read-Host "Press Enter to continue"
