# Incident Response

## Severity levels
- SEV1: a customer-facing service is down or data may be lost or exposed. Acknowledge within 15 minutes, 24/7.
- SEV2: a major feature is degraded for many customers, or there is no workaround. Acknowledge within 30 minutes during business hours and 1 hour outside them.
- SEV3: a minor issue with a workaround. Handle within 2 working days.

## Roles
Every SEV1 and SEV2 has an incident commander (IC). The IC coordinates, decides, and communicates; they do not debug. The on-call engineer is the first IC until someone else takes over.

## Communication
Post updates in the #incidents Slack channel every 30 minutes for SEV1 and every hour for SEV2. Customer-facing status page updates are written by the IC.

## On-call
On-call rotates weekly, Monday 10:00 NPT handover. The on-call engineer must be able to reach a laptop within 15 minutes. On-call engineers receive one day off in lieu for each week on call.

## Postmortems
SEV1 and SEV2 incidents require a blameless postmortem within 5 working days. It must include a timeline, root cause, impact, and action items with owners and due dates.
