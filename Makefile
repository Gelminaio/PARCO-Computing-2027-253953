# Triangle counting with OpenMP - PARCO Deliverable 1
# Run `make help` to see the targets.

CC = gcc
DATA_DIR = data

# graph names: first column of datasets.txt
DATASETS := $(shell awk '$$1 ~ /^[A-Za-z]/ { print $$1 }' datasets.txt)
DATASETS_SMALL = ego-Facebook ca-AstroPh com-DBLP

.PHONY: help data data-small sysinfo

help:
	@echo "make data         download all the graphs in datasets.txt into $(DATA_DIR)/"
	@echo "make data-small   only $(DATASETS_SMALL)"
	@echo "make sysinfo      save the configuration of this machine in results/sysinfo/"

data: $(DATASETS:%=$(DATA_DIR)/%.txt)

data-small: $(DATASETS_SMALL:%=$(DATA_DIR)/%.txt)

$(DATA_DIR)/%.txt:
	DATA_DIR=$(DATA_DIR) ./scripts/download_datasets.sh $*

sysinfo:
	@mkdir -p results/sysinfo
	CC=$(CC) ./scripts/sysinfo.sh > results/sysinfo/$$(hostname -s).txt
	@echo "saved results/sysinfo/$$(hostname -s).txt"
