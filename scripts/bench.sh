#!/usr/bin/env bash
#runs all the benchmarks on this machine and saves them in results/<host>/
#GRAPHS, RUNS and MAX_THREADS can be changed, for example: GRAPHS="com-DBLP com-Youtube" RUNS=5 make bench

cd "$(dirname "$0")/.." || exit 1
DATA_DIR=${DATA_DIR:-data}
GRAPHS=${GRAPHS:-"ego-Facebook ca-AstroPh com-DBLP roadNet-CA com-Youtube as-Skitter com-LiveJournal com-Orkut"}
RUNS=${RUNS:-10}
MAX=${MAX_THREADS:-$(nproc)}
out=results/$(hostname -s)
mkdir -p "$out"

#thread counts: these ones below MAX, then MAX
threads=1
for p in 2 4 6 8 12 16 20 24 32 48 64 96 128; do
    if [ "$p" -lt "$MAX" ]; then
        threads="$threads,$p"
    fi
done
if [ "$MAX" -gt 1 ]; then
    threads="$threads,$MAX"
fi

#one place per core, and every run prints where its threads are
export OMP_PLACES=cores
export OMP_DISPLAY_AFFINITY=TRUE
export OMP_AFFINITY_FORMAT="%N threads: thread %n on cpus %A"

#the results of the last time are kept as .old
for f in bench.csv chunks.csv bench.log graphs.txt sysinfo.txt; do
    if [ -f "$out/$f" ]; then
        mv "$out/$f" "$out/$f.old"
    fi
done

#true if graph $1 is in GRAPHS and in DATA_DIR
want() {
    case " $GRAPHS " in
    *" $1 "*) [ -f "$DATA_DIR/$1.txt" ] ;;
    *) return 1 ;;
    esac
}

#bench GRAPH ORDER SCHEDULE BIND THREADS: one call of bin/bench, its lines go to bench.csv
bench() {
    want "$1" || return 0
    #com-Orkut takes minutes for every setting, so only 5 runs, the minimum of D1
    runs=$RUNS
    if [ "$1" = com-Orkut ] && [ "$runs" -gt 5 ]; then
        runs=5
    fi
    echo "$(date +%H:%M:%S)  $1 $2 $3 $4, threads $5"
    echo "== $1 $2 $3 $4" >> "$out/bench.log"
    if ! OMP_SCHEDULE=$3 OMP_PROC_BIND=$4 bin/bench "$DATA_DIR/$1.txt" "$2" "$5" "$runs" >> "$out/bench.csv" 2>> "$out/bench.log"; then
        echo "bin/bench failed, see $out/bench.log"
        exit 1
    fi
}

#the machine, as Lab 6 asks
{
    CC=${CC:-gcc} ./scripts/sysinfo.sh
    echo "CFLAGS:   ${CFLAGS:-see Makefile}"
    echo "runs:     $RUNS (com-Orkut 5), threads $threads"
    echo
    lscpu -e=CPU,CORE,SOCKET,NODE,CACHE
    if command -v numactl > /dev/null; then
        echo
        numactl --hardware
    fi
} > "$out/sysinfo.txt"

#size and degrees of every graph
for g in $GRAPHS; do
    if want "$g"; then
        echo "== $g"
        bin/graphinfo "$DATA_DIR/$g.txt"
    fi
done > "$out/graphs.txt"

#1 strong scaling: degree order, dynamic,64, close
for g in $GRAPHS; do
    bench "$g" degree dynamic,64 close "seq,$threads"
done

#2 the heaviest chunks, on one thread: the limit of the speedup with schedule(dynamic, c)
#3 times, because the time of a single row changes from run to run
for g in $GRAPHS; do
    for order in degree id; do
        if want "$g"; then
            for r in 1 2 3; do
                echo "$(date +%H:%M:%S)  $g $order, heaviest chunks, run $r"
                if ! bin/chunks "$DATA_DIR/$g.txt" $order >> "$out/chunks.csv"; then
                    echo "bin/chunks failed"
                    exit 1
                fi
            done
        fi
    done
done

#3 the claim: id order with chunks of 64 and of 1, on the graphs with hubs and on one without
for g in com-Youtube as-Skitter com-LiveJournal; do
    bench "$g" id dynamic,64 close "seq,$threads"
    bench "$g" id dynamic,1 close "$threads"
done
bench com-Orkut id dynamic,64 close "seq,$MAX"

#4 schedules and chunk sizes with all the threads, both orders
for g in roadNet-CA com-Youtube as-Skitter com-LiveJournal; do
    for order in degree id; do
        for s in static dynamic,1 dynamic,16 dynamic,64 dynamic,256 dynamic,1024 guided; do
            bench "$g" $order $s close "$MAX"
        done
    done
done

#5 mapping: spread instead of close, from 2 threads
for g in com-Youtube as-Skitter com-LiveJournal com-Orkut; do
    bench "$g" degree dynamic,64 spread "${threads#1,}"
done

echo "$(date +%H:%M:%S)  done, results in $out/"
