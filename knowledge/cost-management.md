# Cloud Cost Management

## Tagging
Every AWS resource must have the tags Project, Environment and Owner. Untagged resources found by the weekly scan are reported to the owner's team lead.

## Budgets
Each project has a monthly AWS Budget. Alerts go to the project owner at 80% of actual spend and at 100% of forecast spend.

## Approvals
Any new resource or change expected to cost more than USD 500 per month needs approval from the engineering manager before it is created.

## Non-production environments
Development and test environments are shut down automatically at 20:00 NPT and started at 08:00 NPT on working days. Prefer serverless services and Graviton (arm64) instances, which are usually cheaper.

## Reviews
The platform team runs a cost review on the first Monday of every month and shares the top 5 savings opportunities.
