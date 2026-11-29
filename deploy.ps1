# Usage (PowerShell, inside the unzipped folder):
#   powershell -ExecutionPolicy Bypass -File .\deploy.ps1 -ProjectId YOUR_PROJECT_ID
param(
  [Parameter(Mandatory=$true)][string]$ProjectId,
  [string]$Region = "northamerica-northeast2"
)
$ErrorActionPreference = "Stop"
function Run { $cmd, $rest = $args; & $cmd @rest; if ($LASTEXITCODE -ne 0) { throw "Command failed: $args" } }

Run gcloud config set project $ProjectId
Run gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

$ApiKey = -join ((1..32) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) })

Run gcloud run deploy grid-stress-api --source . --region $Region --memory 2Gi --cpu 1 `
  --set-env-vars "SERVICE=api,API_KEY=$ApiKey" --allow-unauthenticated
# UI keeps the LLM briefing on: Gemini on Vertex AI via the service account (needs roles/aiplatform.user).
Run gcloud run deploy grid-stress-ui --source . --region $Region --memory 2Gi --cpu 1 `
  --set-env-vars "SERVICE=ui,LLM_PROVIDER=vertex,VERTEX_PROJECT=$ProjectId,VERTEX_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview" `
  --allow-unauthenticated

Write-Host "`nAPI key (send as X-API-Key header): $ApiKey"
