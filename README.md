# BMI Calculator

Enter weight and height; the Body Mass Index and category are computed by **AWS Lambda** (not in the browser).

## AWS services used

- **AWS Lambda** - computes BMI and category
- **API Gateway (HTTP API)** - exposes the function over HTTP
- **Amazon S3** - hosts the page (optional; you can also open it locally)

## How it works

`index.html` calls `GET /bmi?weight=<kg>&height=<cm>`. The Lambda returns `BMI = weight / height^2` and a category (Underweight/Normal/Overweight/Obese).

## API contract

```
GET /bmi?weight=70&height=175
-> 200 { "bmi": 22.9, "category": "Normal" }
```

## Files

- `index.html` - the front-end
- `config.js` - holds the API base URL (set after you deploy)
- `lambda.py` - the Lambda function source

## Deploy

Requires the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured with credentials. Set these once:

```bash
REGION=us-east-1
FN=bmi-calculator
```

1. Create an execution role for the function:

```bash
ROLE_ARN=$(aws iam create-role --role-name ${FN}-role \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}' \
  --query 'Role.Arn' --output text)
aws iam attach-role-policy --role-name ${FN}-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
```

2. Package and create the Lambda:

```bash
cp lambda.py index.py && zip function.zip index.py
aws lambda create-function --function-name $FN \
  --runtime python3.12 --handler index.handler \
  --zip-file fileb://function.zip --role $ROLE_ARN --region $REGION
```

3. Create an HTTP API, route, and permission:

```bash
API_ID=$(aws apigatewayv2 create-api --name ${FN}-api --protocol-type HTTP \
  --cors-configuration AllowOrigins="*",AllowMethods="GET,OPTIONS" \
  --target arn:aws:lambda:$REGION:$(aws sts get-caller-identity --query Account --output text):function:$FN \
  --query ApiId --output text --region $REGION)
aws lambda add-permission --function-name $FN --statement-id apigw \
  --action lambda:InvokeFunction --principal apigateway.amazonaws.com --region $REGION \
  --source-arn "arn:aws:execute-api:$REGION:$(aws sts get-caller-identity --query Account --output text):$API_ID/*/*"
API_URL=$(aws apigatewayv2 get-api --api-id $API_ID --query ApiEndpoint --output text --region $REGION)
echo "API_URL=$API_URL"
```

The default route created by `--target` maps every path to the function, so `GET /bmi` reaches your Lambda.

4. Point the page at your API and run it:

```bash
echo "window.API_BASE_URL = \"$API_URL\";" > config.js
python -m http.server 8000     # then open http://localhost:8000
```

## Tear down

```bash
aws apigatewayv2 delete-api --api-id $API_ID --region $REGION
aws lambda delete-function --function-name $FN --region $REGION
aws iam detach-role-policy --role-name ${FN}-role --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name ${FN}-role
```
