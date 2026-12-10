# Backup and Disaster Recovery

## Backups
- Amazon RDS: automated backups are kept for 7 days in development and 35 days in production.
- Amazon S3: versioning is enabled on all buckets that hold customer data.
- DynamoDB: point-in-time recovery is enabled for production tables.

## Recovery targets
For production systems the recovery point objective (RPO) is 1 hour and the recovery time objective (RTO) is 4 hours.

## Cross-region copies
Production backups are copied to a second AWS region, ap-southeast-4 (Melbourne), every day.

## Restore tests
A restore test is done every quarter. A backup that has never been restored is not considered a backup. Results are recorded in the DR log.
