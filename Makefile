# Triangle counting with OpenMP - PARCO Deliverable 1
# Run `make help` to see the targets.

CC = gcc
CFLAGS = -O2 -std=c11 -Wall -Wextra -fopenmp
DATA_DIR = data
SYSINFO = results/sysinfo/$(shell hostname -s).txt

# graph names: first column of datasets.txt
DATASETS := $(shell awk '$$1 ~ /^[A-Za-z]/ { print $$1 }' datasets.txt)
DATASETS_SMALL = ego-Facebook ca-AstroPh com-DBLP

.PHONY: all help test verify bench plots data data-small sysinfo clean

all: bin/graphinfo bin/tc bin/tc_omp bin/bench bin/chunks

help:
	@echo "make              build the programs in bin/: graphinfo, tc, tc_omp, bench and chunks"
	@echo "make test         run them on the small graphs in tests/"
	@echo "make verify       compare the triangles of the graphs in $(DATA_DIR)/ with SNAP"
	@echo "make bench        run all the benchmarks, results in results/<host>/ (about an hour)"
	@echo "make plots        tables and figures from results/*/bench.csv"
	@echo "make data         download all the graphs in datasets.txt into $(DATA_DIR)/"
	@echo "make data-small   only $(DATASETS_SMALL)"
	@echo "make sysinfo      save the configuration of this machine in results/sysinfo/"
	@echo "make clean        delete bin/"

bin/graphinfo: src/graphinfo.c src/graph.c src/graph.h
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ src/graphinfo.c src/graph.c

bin/tc: src/tc.c src/count.c src/count.h src/graph.c src/graph.h
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ src/tc.c src/count.c src/graph.c

bin/tc_omp: src/tc_omp.c src/count.c src/count.h src/graph.c src/graph.h
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ src/tc_omp.c src/count.c src/graph.c

bin/bench: src/bench.c src/count.c src/count.h src/graph.c src/graph.h
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ src/bench.c src/count.c src/graph.c

bin/chunks: src/chunks.c src/count.c src/count.h src/graph.c src/graph.h
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ src/chunks.c src/count.c src/graph.c

test: bin/graphinfo bin/tc bin/tc_omp
	./tests/run_tests.sh

verify: bin/tc bin/tc_omp
	DATA_DIR=$(DATA_DIR) ./scripts/verify_snap.sh

bench: all
	CFLAGS="$(CFLAGS)" DATA_DIR=$(DATA_DIR) ./scripts/bench.sh

plots:
	python3 scripts/plots.py

data: $(DATASETS:%=$(DATA_DIR)/%.txt)

data-small: $(DATASETS_SMALL:%=$(DATA_DIR)/%.txt)

$(DATA_DIR)/%.txt:
	DATA_DIR=$(DATA_DIR) ./scripts/download_datasets.sh $*

# write to .part first, so git describe does not see the old record as changed
sysinfo:
	@mkdir -p results/sysinfo
	CC=$(CC) ./scripts/sysinfo.sh > $(SYSINFO).part
	@mv $(SYSINFO).part $(SYSINFO)
	@echo "saved $(SYSINFO)"

clean:
	rm -rf bin
