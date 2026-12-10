# Security Baseline

## Secrets
Never commit secrets (passwords, API keys, tokens) to Git. Store them in AWS Secrets Manager. Secrets are rotated every 90 days. Secret scanning runs on every pull request.

## Encryption
All data is encrypted at rest with AWS KMS and in transit with TLS 1.2 or higher.

## Network
Security groups must not allow SSH (port 22) or RDP (port 3389) from 0.0.0.0/0. Use AWS Systems Manager Session Manager instead of SSH.

## Patching
Vulnerabilities must be fixed within these times: critical within 7 days, high within 30 days, medium within 90 days.

## Logging
AWS CloudTrail is enabled in every account and logs are kept for 1 year.
