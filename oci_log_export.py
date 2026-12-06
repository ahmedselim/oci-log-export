#!/usr/bin/env python3

"""
OCI Logging Exporter

Downloads log entries from a specified OCI Logging log and exports
them to a JSON file. Works with any OCI Logging log (WAF, audit,
load balancer, VCN flow, custom). No filtering is applied.

Requirements:
    pip install oci

Example:
    python oci_log_export.py \
        --log-ocid "ocid1.log.oc1..YOUR_LOG_OCID" \
        --compartment-ocid "ocid1.compartment.oc1..YOUR_COMPARTMENT_OCID" \
        --log-group-ocid "ocid1.loggroup.oc1..YOUR_LOG_GROUP_OCID" \
        --start "2026-10-28T00:00:00Z" \
        --end "2026-10-29T00:00:00Z" \
        --output "logs_export.json"
"""

import argparse
import json
import os
import sys

from datetime import datetime, timezone

import oci
from oci.exceptions import ServiceError


def parse_datetime(value):
    """Parse an ISO-8601 timestamp and normalize it to UTC."""
    try:
        parsed = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid timestamp: {value}. "
            "Expected YYYY-MM-DDTHH:MM:SSZ."
        ) from exc

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def export_logs(
    config,
    compartment_id,
    log_group_id,
    log_id,
    start_time,
    end_time,
    page_size,
    output_file,
):
    """Download and export all log entries returned by OCI."""

    if start_time >= end_time:
        raise ValueError("Start time must be earlier than end time.")

    client = oci.loggingsearch.LogSearchClient(config)

    search_scope = (
        f"{compartment_id}/{log_group_id}/{log_id}"
    )

    # No filter is applied. All entries from the selected log are returned.
    query = f'search "{search_scope}"'

    all_logs = []
    page = None
    pages_read = 0

    print("=" * 70)
    print("OCI LOGGING EXPORT")
    print("=" * 70)
    print(f"Region:      {config['region']}")
    print(f"Log OCID:    {log_id}")
    print(f"Start time:  {start_time.isoformat()}")
    print(f"End time:    {end_time.isoformat()}")
    print(f"Page size:   {page_size}")
    print(f"Output:      {output_file}")
    print("=" * 70)
    print("\nDownloading logs...\n")

    while True:
        response = client.search_logs(
            search_logs_details=(
                oci.loggingsearch.models.SearchLogsDetails(
                    time_start=start_time,
                    time_end=end_time,
                    search_query=query,
                    is_return_field_info=False,
                )
            ),
            limit=page_size,
            page=page,
        )

        entries = response.data.results or []
        pages_read += 1

        for entry in entries:
            all_logs.append(oci.util.to_dict(entry))

        print(
            f"Pages downloaded: {pages_read} | "
            f"Logs downloaded: {len(all_logs)}",
            end="\r",
            flush=True,
        )

        # Continue until OCI returns no next-page token.
        page = response.headers.get("opc-next-page")

        if not page:
            break

    # Create parent directory if necessary.
    parent_directory = os.path.dirname(
        os.path.abspath(output_file)
    )
    os.makedirs(parent_directory, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            all_logs,
            file,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

    print("\n\n" + "=" * 70)
    print("EXPORT COMPLETED")
    print("=" * 70)
    print(f"Pages downloaded: {pages_read}")
    print(f"Total log entries: {len(all_logs)}")
    print(f"Exported file:     {os.path.abspath(output_file)}")
    print("=" * 70)

    return len(all_logs)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Download all available log entries from an "
            "OCI Logging log for a specified time range."
        )
    )

    parser.add_argument(
        "--log-ocid",
        required=True,
        help="OCI Logging log OCID.",
    )

    parser.add_argument(
        "--compartment-ocid",
        required=True,
        help="Compartment OCID containing the log group.",
    )

    parser.add_argument(
        "--log-group-ocid",
        required=True,
        help="OCI Logging log group OCID.",
    )

    parser.add_argument(
        "--start",
        required=True,
        type=parse_datetime,
        help="Start timestamp, e.g. 2026-10-28T00:00:00Z.",
    )

    parser.add_argument(
        "--end",
        required=True,
        type=parse_datetime,
        help="End timestamp, e.g. 2026-10-29T00:00:00Z.",
    )

    parser.add_argument(
        "--config",
        default="~/.oci/config",
        help="OCI configuration file path.",
    )

    parser.add_argument(
        "--profile",
        default="DEFAULT",
        help="OCI configuration profile.",
    )

    parser.add_argument(
        "--page-size",
        type=int,
        default=1000,
        help="Maximum requested entries per page.",
    )

    parser.add_argument(
        "--output",
        default="logs_export.json",
        help="Output JSON filename.",
    )

    args = parser.parse_args()

    if not 1 <= args.page_size <= 1000:
        parser.error("--page-size must be between 1 and 1000.")

    try:
        config = oci.config.from_file(
            file_location=args.config,
            profile_name=args.profile,
        )

        oci.config.validate_config(config)

        export_logs(
            config=config,
            compartment_id=args.compartment_ocid,
            log_group_id=args.log_group_ocid,
            log_id=args.log_ocid,
            start_time=args.start,
            end_time=args.end,
            page_size=args.page_size,
            output_file=args.output,
        )

    except (
        ValueError,
        ServiceError,
        oci.exceptions.OciError,
        OSError,
    ) as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()