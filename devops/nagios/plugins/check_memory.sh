#!/bin/sh
available_percent=$(free | awk '/^Mem:/ { if ($2 > 0) print int(($7 / $2) * 100); else print 0 }')

if [ -z "$available_percent" ]; then
  echo "UNKNOWN - could not read memory statistics"
  exit 3
fi

if [ "$available_percent" -lt 10 ]; then
  echo "CRITICAL - ${available_percent}% memory available"
  exit 2
fi

if [ "$available_percent" -lt 20 ]; then
  echo "WARNING - ${available_percent}% memory available"
  exit 1
fi

echo "OK - ${available_percent}% memory available"
exit 0