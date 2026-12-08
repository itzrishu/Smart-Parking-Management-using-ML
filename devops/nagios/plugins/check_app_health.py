#!/usr/bin/env python3
"""Nagios plugin that reads the application's real /health response."""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--component", choices=("application", "database"), required=True)
    parser.add_argument("--url", default="http://127.0.0.1:5000/health")
    args = parser.parse_args()

    try:
        try:
            response = urlopen(args.url, timeout=5)
            payload = json.load(response)
        except HTTPError as error:
            payload = json.loads(error.read().decode("utf-8"))
    except (OSError, URLError, ValueError) as error:
        print(f"CRITICAL - health endpoint unavailable: {error}")
        return 2

    status = payload.get(args.component, "unknown")
    if status == "ok":
        print(f"OK - {args.component} is available")
        return 0
    print(f"CRITICAL - {args.component} status is {status}")
    return 2


if __name__ == "__main__":
    sys.exit(main())