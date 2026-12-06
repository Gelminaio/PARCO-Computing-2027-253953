#!/usr/bin/env bash
#runs graphinfo on the graphs in tests/ and compares with expected.txt

cd "$(dirname "$0")/.." || exit 1
fail=0

while read -r name n m dmax; do
    case "$name" in ""|"#"*) continue ;; esac
    if ! out=$(bin/graphinfo "tests/$name.txt"); then
        echo "FAIL  $name: graphinfo failed"
        fail=1
        continue
    fi
    got=$(echo "$out" | awk '$1 == "n" { n = $2 } $1 == "m" { m = $2 } $1 == "degree" { d = $NF } END { print n, m, d }')
    if [ "$got" = "$n $m $dmax" ]; then
        echo "ok    $name"
    else
        echo "FAIL  $name: got $got, expected $n $m $dmax"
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
