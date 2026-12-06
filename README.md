# OCI Logging Export

This script downloads every entry from an OCI Logging log for a time window you choose and saves them to a JSON file. It works with any OCI Logging log, including WAF, audit, load balancer, VCN flow, and custom logs. It uses the OCI Python SDK, reads your credentials from `~/.oci/config`, and follows result pages until it has everything. It doesn't filter anything, so you filter the JSON afterward.

## Why I wrote it

The Logging Search page in the Console is good for looking at a few events. It isn't good for pulling a complete set out of a log. This script does that:

- It exports all pages for the window, not just the first screen.
- You get one JSON file you can open in Python, jq, Excel, or a SIEM.
- Same start and end times, same output. That matters when you need to reproduce an export for an audit or an incident report.
- It runs anywhere the OCI SDK runs: a jump host, a CI job, or a cron schedule.

## Limitations to know about

- **14-day search window.** Oracle's documentation says log search supports a 14-day range. The script accepts longer ranges, but the API may reject them. For longer periods, run the script once per 14-day window.
- **Retention.** Logs are only searchable while they're retained. You can set retention in 30-day steps up to 180 days. After that, the logs are gone from search.
- **WAF default retention.** The WAF docs say WAF logs are kept seven days by default. If you need longer, you can ask for an S3 bucket to receive them. Check the retention on your log in the Logging service, since it may be shorter than 180 days.
- **Logging has to be enabled first.** The log must be enabled and attached to a log group before anything can be exported. Events from before that aren't available.
- **One region per run.** The script uses the region in your config. Other regions need a separate run.
- **Everything is held in memory.** The script builds the full list before writing the file. Very large windows can use a lot of memory, so split them up or change the script to write each page as it comes in.
- **Page size is capped at 1000.** Bigger exports mean more API calls, which can be slower and may get throttled.
- **No retries.** If a throttling error stops the run partway through, the script exits without writing the file. Rerun the same window, or add exponential backoff.
- **Recent events can be late.** Ingestion takes a little time, so the newest entries may not show up right away. Leave a buffer at the end of your window, or rerun later.

## Requirements

- Python 3.8 or newer
- The OCI Python SDK: `pip install -r requirements.txt`
- An OCI config file at `~/.oci/config`

## Installation

 - Install requirements 
```bash
pip install -r requirements.txt
```
 - Create API Key on OCI from https://cloud.oracle.com/identity/domains/my-profile/auth-tokens
 - Download API Key & Create ~/.oci/config 
 - Verify OCI connection
```bash
oci os ns get
```

## Usage

```bash
python oci_log_export.py \
  --log-ocid "ocid1.log.oc1..YOUR_LOG_OCID" \
  --log-group-ocid "ocid1.loggroup.oc1..YOUR_LOG_GROUP_OCID" \
  --compartment-ocid "ocid1.compartment.oc1..YOUR_COMPARTMENT_OCID" \
  --start "2026-12-01T00:00:00Z" \
  --end "2026-12-06T00:00:00Z" \
  --output "logs_export.json"
```

## Parameters

### Required

| Parameter | Description | Example |
|---|---|---|
| `--log-ocid` | OCID of the specific log to export. Copy it from the log's details page, not the log group. | `ocid1.log.oc1.me-jeddah-1.…` |
| `--log-group-ocid` | OCID of the log group that contains the log. | `ocid1.loggroup.oc1.me-jeddah-1.…` |
| `--compartment-ocid` | OCID of the compartment that contains the log group. | `ocid1.compartment.oc1..…` |
| `--start` | Start of the time window in ISO 8601 format, in UTC. A timestamp without a zone is treated as UTC. | `2026-12-01T00:00:00Z` |
| `--end` | End of the time window, same format as `--start`. Must be later than `--start`. | `2026-12-06T00:00:00Z` |

### Optional

| Parameter | Default | Description |
|---|---|---|
| `--config` | `~/.oci/config` | Path to the OCI config file. |
| `--profile` | `DEFAULT` | Profile in the config file to use for credentials and region. |
| `--page-size` | `1000` | Entries requested per API call. Must be between 1 and 1000. |
| `--output` | `logs_export.json` | Name or path of the JSON file to write. Parent folders are created if needed. |

### Notes

- **Region** comes from the config profile. To export from another region, use a profile for that region.
- **Filtering** is not applied. Every entry in the window is exported.
- **Output** is a JSON array of entries, indented and UTF-8 encoded.
- **Errors** (bad timestamps, a start time not before the end time, an invalid page size, config problems, or OCI service errors) print a message to stderr and exit with status 1.

Other options are `--config`, `--profile`, `--page-size`, and `--output`, listed above.

## Sources

- Oracle, Logging Search: https://docs.oracle.com/iaas/Content/Logging/Concepts/searchinglogs.htm
- Oracle, Editing a Log (retention): https://docs.oracle.com/en-us/iaas/Content/Logging/Task/update-logging-log.htm
- Oracle, WAF Logs (retention): https://docs.oracle.com/iaas/Content/WAF/Tasks/logs.htm