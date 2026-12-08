#!/usr/bin/env bash
#runs tc and tc_omp on the graphs of datasets.txt found in data/ and compares the triangles with SNAP

cd "$(dirname "$0")/.." || exit 1
DATA_DIR=${DATA_DIR:-data}
fail=0
found=0

while read -r name nodes edges triangles rest || [ -n "$name" ]; do
    case "$name" in ""|"#"*) continue ;; esac
    file="$DATA_DIR/$name.txt"
    if [ ! -f "$file" ]; then
        echo "skip  $name: no $file"
        continue
    fi
    found=1
    if ! out=$(bin/tc "$file") || ! omp=$(bin/tc_omp "$file"); then
        echo "FAIL  $name: tc or tc_omp failed"
        fail=1
        continue
    fi
    t=$(echo "$out" | awk '$1 == "triangles" { print $2 }')
    secs=$(echo "$out" | awk '$1 == "count" { print $2 }')
    t_omp=$(echo "$omp" | awk '$1 == "triangles" { print $2 }')
    secs_omp=$(echo "$omp" | awk '$1 == "count" { print $2 }')
    threads=$(echo "$omp" | awk '$1 == "threads" { print $2 }')
    if [ "$t" = "$triangles" ] && [ "$t_omp" = "$triangles" ]; then
        echo "ok    $name: $t triangles, count $secs s, $secs_omp s with $threads threads"
    else
        echo "FAIL  $name: tc $t, tc_omp $t_omp triangles, SNAP says $triangles"
        fail=1
    fi
done < datasets.txt

if [ $found -eq 0 ]; then
    echo "no graph found in $DATA_DIR/, run make data or make data-small first"
    exit 1
fi
[ $fail -eq 0 ] && echo "all counts equal SNAP's"
exit $fail
