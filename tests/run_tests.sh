#!/usr/bin/env bash
#runs graphinfo, tc and tc_omp on the graphs in tests/ and compares with expected.txt

cd "$(dirname "$0")/.." || exit 1
fail=0

while read -r name n m dmax t || [ -n "$name" ]; do
    case "$name" in ""|"#"*) continue ;; esac
    if ! out=$(bin/graphinfo "tests/$name.txt"); then
        echo "FAIL  $name: graphinfo failed"
        fail=1
        continue
    fi
    got=$(echo "$out" | awk '$1 == "n" { n = $2 } $1 == "m" { m = $2 } $1 == "degree" { d = $NF } END { print n, m, d }')
    #the count must not depend on the order of the vertices
    for order in degree id; do
        got="$got $(bin/tc "tests/$name.txt" $order | awk '$1 == "triangles" { print $2 }')"
    done
    #nor on the threads and the schedule: all the runs of tc_omp must give one value
    omp=$(for threads in 1 2 3 4; do
        for schedule in static static,1 dynamic,1 guided; do
            OMP_NUM_THREADS=$threads OMP_SCHEDULE=$schedule bin/tc_omp "tests/$name.txt" | awk '$1 == "triangles" { print $2 }'
        done
    done | sort -u | xargs)
    got="$got $omp"
    if [ "$got" = "$n $m $dmax $t $t $t" ]; then
        echo "ok    $name"
    else
        echo "FAIL  $name: got $got, expected $n $m $dmax $t $t $t"
        fail=1
    fi
done < tests/expected.txt

#bad.txt has one id at line 4, graphinfo must stop there
if err=$(bin/graphinfo tests/bad.txt 2>&1); then
    echo "FAIL  bad: no error"
    fail=1
elif [[ "$err" == *":4:"* ]]; then
    echo "ok    bad ($err)"
else
    echo "FAIL  bad: $err"
    fail=1
fi

[ $fail -eq 0 ] && echo "all tests passed"
exit $fail
