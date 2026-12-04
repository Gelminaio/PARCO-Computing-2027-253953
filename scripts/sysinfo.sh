#!/usr/bin/env bash
# Print the machine details needed in the report (CPU, caches, memory, OS,
# compiler, OpenMP). Run by `make sysinfo`.

CC="${CC:-gcc}"

echo "date:     $(date '+%Y-%m-%d %H:%M')"
echo "host:     $(hostname)"
echo "os:       $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r)"
echo "memory:   $(free -h | awk '/^Mem:/ { print $2 }')"
echo "compiler: $("$CC" --version | head -n 1)"
# 201511 = OpenMP 4.5, 201811 = 5.0
echo "_OPENMP:  $(echo | "$CC" -fopenmp -dM -E - | awk '$2 == "_OPENMP" { print $3 }')"
vars="$(env | grep '^OMP_' | tr '\n' ' ')"
echo "OMP vars: ${vars:-none}"
echo "commit:   $(git describe --always --dirty 2>/dev/null)"
echo
lscpu | grep -E '^(CPU\(s\):|Model name|Thread|Core|Socket|CPU max MHz|L1d|L1i|L2|L3|NUMA)'
