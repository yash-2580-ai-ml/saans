@echo off
setlocal
set AWS_DEFAULT_REGION=ap-south-1
set AWS_PAGER=
echo === retry table ===
aws dynamodb create-table --table-name saans-cache --attribute-definitions AttributeName=pk,AttributeType=S --key-schema AttributeName=pk,KeyType=HASH --billing-mode PAY_PER_REQUEST
echo === function state ===
aws lambda get-function --function-name saans --query "Configuration.State" --output text >nul 2>&1
if errorlevel 1 goto :create
echo exists - updating code
aws lambda update-function-code --function-name saans --zip-file fileb://function.zip >nul
aws lambda wait function-updated --function-name saans
goto :url
:create
echo creating function
aws lambda create-function --function-name saans --runtime python3.11 --role arn:aws:iam::586498527513:role/saans-lambda-role --handler app.main.handler --zip-file fileb://function.zip --timeout 20 --memory-size 512 --environment "Variables={TABLE_NAME=saans-cache,OPENAQ_BASE=file://app/seed/stations.json,BEDROCK_MODEL_ID=apac.amazon.nova-lite-v1:0}"
if errorlevel 1 goto :fail
aws lambda wait function-active --function-name saans
:url
echo === public url ===
aws lambda create-function-url-config --function-name saans --auth-type NONE --cors file://cors.json
aws lambda add-permission --function-name saans --statement-id FunctionURLAllowPublicAccess --action lambda:InvokeFunctionUrl --principal "*" --function-url-auth-type NONE
aws lambda add-permission --function-name saans --statement-id FunctionURLAllowPublicInvoke --action lambda:InvokeFunction --principal "*"
echo.
echo === YOUR URL ===
aws lambda get-function-url-config --function-name saans --query FunctionUrl --output text
for /f "delims=" %%u in ('aws lambda get-function-url-config --function-name saans --query FunctionUrl --output text') do set URL=%%u
echo === test localities ===
curl -s -m 25 "%URL%localities"
echo.
echo === test windows ===
curl -s -m 25 -X POST "%URL%windows" -H "Content-Type: application/json" -d "{\"locality_id\":\"anand-vihar\",\"child_age\":5,\"planned_time\":\"08:00\"}"
echo.
echo === done ===
goto :eof
:fail
echo FAILED - paste the last error line above, nothing else