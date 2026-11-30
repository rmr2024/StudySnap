#!/usr/bin/env bash
# One-command deploy: builds the backend with SAM, then uploads the frontend wired to your API.
# Requires: AWS CLI (configured), AWS SAM CLI, Bedrock model access enabled in your region.
set -euo pipefail

STACK="${STACK_NAME:-studysnap}"
REGION="${AWS_REGION:-us-east-1}"

sam build
sam deploy --stack-name "$STACK" --region "$REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset

out() { aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

API_URL="$(out ApiUrl)"
BUCKET="$(out FrontendBucketName)"

mkdir -p .dist
sed "s#REPLACE_WITH_API_URL#${API_URL}#" frontend/index.html > .dist/index.html
aws s3 cp .dist/index.html "s3://${BUCKET}/index.html" --region "$REGION" --content-type text/html

echo
echo "✅ StudySnap is live: $(out WebsiteUrl)"
echo "   API: ${API_URL}"
