# Deployment Policy

## Change windows
Production deployments are allowed Sunday to Thursday, 10:00 to 16:00 Nepal Time (NPT). No production deployments on Friday, Saturday or public holidays, except approved hotfixes.

## Approvals
Every production deployment needs one approval from a reviewer who did not write the change. Approval happens in the GitHub "prod" environment. Infrastructure changes also need the Terraform plan attached to the pull request.

## Release method
All services use canary releases. A new version first receives 10% of traffic for at least 10 minutes. If the error rate or p95 latency alarm fires during the canary, the release is rolled back automatically. Only after a healthy canary is the new version promoted to 100%.

## Hotfixes
A hotfix is a fix for an active SEV1 or SEV2 incident. Hotfixes may be deployed outside the change window with approval from the incident commander. A normal pull request with tests must follow within 2 working days.

## Rollback
Any engineer may roll back a production release without asking for approval. Roll back first, investigate second.
