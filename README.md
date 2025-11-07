# AWS Project — Deployment README

## Overview
This repository contains an AWS-deployed project. The architecture and details are documented in the project report: [AWS_PROJECT_REPORT.pdf](c:\Users\ARYA MULAY\OneDrive\Desktop\projects\aws project\AWS_PROJECT_REPORT.pdf).

The deployment was performed using the Amazon CLI (AWS CLI). Below are concise, step‑by‑step instructions you can reuse to reproduce or update the deployment.

## Prerequisites
1. Install AWS CLI v2: https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html  
2. Configure credentials: `aws configure` (Access Key ID, Secret Access Key, default region, output format)  
3. Ensure an IAM user/role with required permissions (S3, EC2, CloudFormation, Lambda, Elastic Beanstalk, CloudWatch) is available.  
4. Have your app artifact ready (e.g., `dist/`, `app.zip`, `function.zip`).

## Common deployment flows (AWS CLI examples)

### Static website (S3 + optional CloudFront)
1. Create bucket (replace region and name):
   - `aws s3 mb s3://my-static-bucket --region us-east-1`
2. Upload and make public:
   - `aws s3 sync ./dist s3://my-static-bucket --acl public-read`
3. Enable website hosting:
   - `aws s3 website s3://my-static-bucket --index-document index.html --error-document 404.html`
4. (Optional) Create CloudFront distribution (use console or CloudFormation).

### EC2 (simple instance + user-data)
1. Prepare key pair and security group in AWS Console or CLI.
2. Launch instance with user-data (bootstrap script):
   - `aws ec2 run-instances --image-id ami-xxxxxxxx --count 1 --instance-type t2.micro --key-name MyKey --security-group-ids sg-xxxxxxxx --subnet-id subnet-xxxxxxxx --user-data file://user-data.sh`
3. Get public IP:
   - `aws ec2 describe-instances --instance-ids i-xxxxxxxx --query "Reservations[].Instances[].PublicIpAddress" --output text`
4. SSH:
   - `ssh -i MyKey.pem ec2-user@<PUBLIC_IP>`

### Elastic Beanstalk (zip upload via S3 + deploy)
1. Upload app version to S3:
   - `aws s3 cp app.zip s3://my-bucket/app-v1.zip`
2. Create application version:
   - `aws elasticbeanstalk create-application-version --application-name MyApp --version-label v1 --source-bundle S3Bucket="my-bucket",S3Key="app-v1.zip"`
3. Update environment:
   - `aws elasticbeanstalk update-environment --environment-name MyEnv --version-label v1`

### Lambda (serverless function)
1. Package function: `zip -r function.zip index.js node_modules/`
2. Create function:
   - `aws lambda create-function --function-name MyFunction --runtime nodejs14.x --role arn:aws:iam::123456789012:role/lambda-exec --handler index.handler --zip-file fileb://function.zip`
3. Update code:
   - `aws lambda update-function-code --function-name MyFunction --zip-file fileb://function.zip`

### CloudFormation (infrastructure as code)
1. Deploy stack:
   - `aws cloudformation deploy --template-file template.yaml --stack-name my-stack --capabilities CAPABILITY_NAMED_IAM --parameter-overrides Key=Value`
2. Monitor events:
   - `aws cloudformation describe-stack-events --stack-name my-stack`

## Verifying & logs
- Check CloudWatch logs:
  - `aws logs describe-log-groups` and `aws logs tail /aws/lambda/MyFunction --follow`
- For EC2, SSH and inspect system logs or application logs in the instance.
- For Beanstalk, get environment status:
  - `aws elasticbeanstalk describe-environments --application-name MyApp`

## Rollback / Update
- For Lambda/EB, deploy a previous version (use version labels).
- For CloudFormation, update the template to a stable version or perform stack rollback via:
  - `aws cloudformation update-stack` or use console to trigger rollback.

## Troubleshooting
- Ensure AWS CLI region matches resources.
- Confirm IAM permissions for the user/role executing commands.
- Use `--debug` flag on AWS CLI commands for verbose output: `aws <service> <command> --debug`

## Notes
- Replace placeholder ARNs, IDs, bucket names, and file names with your project-specific values.
- See the full project documentation: https://docs.google.com/document/d/1R9fWxMBp-5Yh85OtD90H0AQRJjk1BI1etaTBA6GMbcQ/edit?usp=sharing