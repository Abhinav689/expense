#!/bin/bash

set -euo pipefail

BASE_URL="http://localhost:8000/api/v1"
TEST_IMAGE="/Users/admin/.cursor/projects/Users-admin-expense-tracker-backend/assets/Screenshot_2026-05-07_at_9.10.31_PM-b64d244c-063f-4bc3-999a-db0a2177f7bf.png"

echo "== Health check =="
curl -s "http://localhost:8000/health" | python3 -m json.tool

echo
echo "== Create test bill =="
BILL_RESPONSE=$(curl -s -X POST "$BASE_URL/expenses/" \
  -H "Content-Type: application/json" \
  -d "{
    \"bill_name\": \"E2E Bill OCR Test\",
    \"bill_number\": \"E2E-$(date +%s)\",
    \"total_amount\": 1234.50,
    \"bill_date\": \"$(date +%Y-%m-%d)\",
    \"transaction_type\": \"OUT\",
    \"description\": \"Automated e2e bill + ocr test\",
    \"vendor_name\": \"Bizwy Test Vendor\",
    \"executive_id\": 1,
    \"tag_id\": 1
  }")
echo "$BILL_RESPONSE" | python3 -m json.tool
BILL_ID=$(BILL_RESPONSE_JSON="$BILL_RESPONSE" python3 -c 'import json, os; print(json.loads(os.environ.get("BILL_RESPONSE_JSON","{}")).get("id",""))')

if [ -z "$BILL_ID" ]; then
  echo "Failed to create bill (missing bill id)"
  exit 1
fi

echo
echo "== Fetch created bill =="
curl -s "$BASE_URL/expenses/$BILL_ID" | python3 -m json.tool

echo
echo "== OCR scan endpoint (upload image) =="
OCR_SCAN_RESPONSE=$(curl -s -X POST "$BASE_URL/ocr/scan" \
  -F "file=@${TEST_IMAGE}" \
  -F "executive_id=1")
echo "$OCR_SCAN_RESPONSE" | python3 -m json.tool

OCR_BILL_ID=$(OCR_SCAN_JSON="$OCR_SCAN_RESPONSE" python3 -c 'import json, os; print(json.loads(os.environ.get("OCR_SCAN_JSON","{}")).get("bill_id",""))')
OCR_ATTACHMENT_ID=$(OCR_SCAN_JSON="$OCR_SCAN_RESPONSE" python3 -c 'import json, os; print(json.loads(os.environ.get("OCR_SCAN_JSON","{}")).get("attachment_id",""))')

if [ -z "$OCR_BILL_ID" ] || [ -z "$OCR_ATTACHMENT_ID" ]; then
  echo "Failed OCR scan flow (missing OCR bill/attachment id)"
  exit 1
fi

echo
echo "== OCR process endpoint (existing attachment) =="
curl -s -X POST "$BASE_URL/ocr/process/$OCR_BILL_ID/$OCR_ATTACHMENT_ID" \
  -F "executive_id=1" | python3 -m json.tool

echo
echo "== Fetch OCR-created bill =="
curl -s "$BASE_URL/expenses/$OCR_BILL_ID" | python3 -m json.tool

echo
echo "== Wallet checks =="
echo "-- wallet balance --"
curl -s "$BASE_URL/wallet/balance" | python3 -m json.tool
echo "-- wallet summary --"
curl -s "$BASE_URL/wallet/summary" | python3 -m json.tool
echo "-- wallet recent --"
curl -s "$BASE_URL/wallet/recent?limit=10" | python3 -m json.tool

echo
echo "== Dashboard checks =="
curl -s "$BASE_URL/dashboard/summary" | python3 -m json.tool

echo
echo "E2E bill + OCR flow test completed successfully."
