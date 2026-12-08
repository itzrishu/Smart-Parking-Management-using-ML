#!/bin/sh
uptime_seconds=$(awk '{print int($1)}' /proc/uptime)

if [ -z "$uptime_seconds" ]; then
  echo "UNKNOWN - could not read system uptime"
  exit 3
fi

if [ "$uptime_seconds" -lt 300 ]; then
  echo "WARNING - host uptime is ${uptime_seconds} seconds"
  exit 1
fi

echo "OK - host uptime is ${uptime_seconds} seconds"
exit 0