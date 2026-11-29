#!/usr/bin/env bash
# Usage: ./deploy.sh YOUR_PROJECT_ID [region]
set -euo pipefail
PROJECT=${1:?project id}; REGION=${2:-northamerica-northeast2}
gcloud config set project "$PROJECT"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
API_KEY=$(openssl rand -hex 16)
gcloud run deploy grid-stress-api --source . --region "$REGION" --memory 2Gi --cpu 1 \
  --set-env-vars SERVICE=api,API_KEY="$API_KEY" --allow-unauthenticated
gcloud run deploy grid-stress-ui --source . --region "$REGION" --memory 2Gi --cpu 1 \
  --set-env-vars SERVICE=ui --allow-unauthenticated
echo "API key (send as X-API-Key header): $API_KEY"
