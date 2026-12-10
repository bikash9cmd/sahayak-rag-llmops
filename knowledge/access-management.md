# Access Management

## AWS access
Engineers access AWS only through IAM Identity Center (SSO). IAM users with long-lived access keys are not allowed. Multi-factor authentication (MFA) is required for every account.

## Requesting access
Request access with a ticket in the IT service desk, naming the AWS account, the permission set, and the reason. Your team lead approves it. Production write access is granted for a maximum of 12 hours at a time.

## Break-glass access
A break-glass role exists for emergencies when SSO is unavailable. Using it automatically alerts the security team, and every use must be explained in a ticket within 24 hours.

## Access reviews
Team leads review all access quarterly and remove anything no longer needed.

## Leaving the company
All access is removed within 24 hours of an employee's last working day.
