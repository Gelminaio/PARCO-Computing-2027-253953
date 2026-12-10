# Exact triangle counting with OpenMP (Deliverable 1)

Project for the course Introduction to Parallel Computing (University of Trento,
a.y. 2026/27, Prof. Flavio Vella), Deliverable 1: exact triangle counting on simple
undirected graphs, sequential and parallel with OpenMP.

Author: Pietro Gelmini, student ID 253953.

## Requirements

Tested on Ubuntu 24.04. You need make, gcc with OpenMP, bash, gzip, curl (or wget)
and sha256sum.

## Datasets

The graphs come from the [SNAP collection](https://snap.stanford.edu/data/).
I use these eight, from 88 thousand to 117 million edges:

| graph | nodes | edges | triangles |
|---|---:|---:|---:|
| ego-Facebook | 4,039 | 88,234 | 1,612,010 |
| ca-AstroPh | 18,772 | 198,110 | 1,351,441 |
| com-DBLP | 317,080 | 1,049,866 | 2,224,385 |
| roadNet-CA | 1,965,206 | 2,766,607 | 120,676 |
| com-Youtube | 1,134,890 | 2,987,624 | 3,056,386 |
| as-Skitter | 1,696,415 | 11,095,298 | 28,769,868 |
| com-LiveJournal | 3,997,962 | 34,681,189 | 177,820,130 |
| com-Orkut | 3,072,441 | 117,185,083 | 627,584,181 |

Nodes, edges and triangles are the values reported by SNAP. `datasets.txt` has the
download link of each graph and the sha256 of the unpacked file.

```sh
make data                                  # all of them (about 640 MB, 2.6 GB unpacked)
make data-small                            # only the three smallest, for quick tests
make data DATASETS="com-DBLP roadNet-CA"   # only the ones you name
```

Each graph is saved in `data/<name>.txt`, and the script checks its sha256 before
keeping it. Graphs already in `data/` are skipped.

## Build and test

```sh
make                              # compiles bin/graphinfo, bin/tc and bin/tc_omp
make test                         # checks them on the small graphs in tests/
bin/graphinfo data/com-DBLP.txt   # loads one graph and prints its size
bin/tc data/com-DBLP.txt          # counts its triangles
bin/tc_omp data/com-DBLP.txt      # counts them in parallel with OpenMP
make verify                       # compares the triangles with SNAP's
```

`graphinfo` removes self-loops and repeated edges and stores the graph in CSR form.
Nodes and edges match SNAP for all eight graphs, except the edges of ca-AstroPh:
198,050 instead of 198,110, because SNAP also counts its 60 self-loops.

`tc` orients every edge from the lower to the higher degree and counts each triangle
once (`bin/tc FILE id` orients by node number instead). `tc_omp` does the same count
with OpenMP and also prints the threads, the schedule and the imbalance (busiest
thread over the mean). The usual OpenMP variables choose the threads, the schedule
(default `dynamic,64`) and where the threads run:

```sh
OMP_NUM_THREADS=6 OMP_SCHEDULE=static bin/tc_omp data/as-Skitter.txt
OMP_PLACES=cores OMP_PROC_BIND=close bin/tc_omp data/as-Skitter.txt
```

`make verify` runs `tc` and `tc_omp` on every graph in `data/` and compares their
triangles with SNAP's: they match for all eight.

## Benchmarks

```sh
make bench               # all the benchmarks on this machine
qsub scripts/bench.pbs   # the same on a whole node of the cluster
make plots               # tables and figures from them (needs python3-matplotlib)
```

`make bench` loads each graph once and times every setting with one warm-up run and
10 timed runs (com-Orkut 5): about 80 minutes on my desktop, a bit more than 3 hours
on a node of the cluster. The time of every run, the machine and where the threads
ran are saved in `results/<host>/`. `make plots` checks that every run found SNAP's
triangles and writes to the same folder the medians, 90th percentiles and speedups
(`summary.csv`, `tables.txt`) and four figures (`fig-*.pdf`). It does every folder
of `results/`, while `python3 scripts/plots.py results/<host>` does only that one.

## Results

`results/` has the runs used in the report, one folder per machine:

- `hpc3-c11-n06`: a whole node of the university's HPC cluster, with 4 Intel Xeon Gold
  6252N (96 cores, no hyper-threading), from 1 to 96 threads; `job.txt` is what the
  job printed.
- `gelmini-ws`: my desktop, an AMD Ryzen 9 7900X (12 cores, 24 hardware threads), from
  1 to 24 threads.

Each folder has the raw times (`bench.csv`, `chunks.csv`, `bench.log`), the machine
(`sysinfo.txt`), the graphs (`graphs.txt`) and what `make plots` wrote from them. The
figures in the report are the ones of the cluster node.

## Machine configuration

`make sysinfo` saves the configuration of the machine (CPU, caches, memory, compiler,
OpenMP version) in `results/sysinfo/<hostname>.txt`.
