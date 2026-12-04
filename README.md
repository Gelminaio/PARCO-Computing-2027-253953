# Exact triangle counting with OpenMP (Deliverable 1)

Project for the course Introduction to Parallel Computing (University of Trento,
a.y. 2026/27, Prof. Flavio Vella), Deliverable 1: exact triangle counting on simple
undirected graphs, sequential and parallel with OpenMP.

Author: Pietro Gelmini, student ID 253953.

## Requirements

Tested on Ubuntu 24.04. You need bash, gzip, curl (or wget) and sha256sum.

## Datasets

The graphs come from the [SNAP collection](https://snap.stanford.edu/data/).
For now I use these five, from 88 thousand to 3 million edges:

| graph | nodes | edges | triangles |
|---|---:|---:|---:|
| ego-Facebook | 4,039 | 88,234 | 1,612,010 |
| ca-AstroPh | 18,772 | 198,110 | 1,351,441 |
| com-DBLP | 317,080 | 1,049,866 | 2,224,385 |
| roadNet-CA | 1,965,206 | 2,766,607 | 120,676 |
| com-Youtube | 1,134,890 | 2,987,624 | 3,056,386 |

Nodes, edges and triangles are the values reported by SNAP. `datasets.txt` has the
download link of each graph and the sha256 of the unpacked file.

```sh
./scripts/download_datasets.sh                # all of them (about 35 MB, 150 MB unpacked)
./scripts/download_datasets.sh ego-Facebook   # only one
```

Each graph is saved in `data/<name>.txt`, and the script checks its sha256 before
keeping it. Graphs already in `data/` are skipped.
