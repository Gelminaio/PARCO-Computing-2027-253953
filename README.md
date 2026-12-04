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

## Machine configuration

`make sysinfo` saves the configuration of the machine (CPU, caches, memory, compiler,
OpenMP version) in `results/sysinfo/<hostname>.txt`.
