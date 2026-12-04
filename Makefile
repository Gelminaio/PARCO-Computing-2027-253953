# Triangle counting with OpenMP - PARCO Deliverable 1
# Run `make help` to see the targets.

DATA_DIR = data

# graph names: first column of datasets.txt
DATASETS := $(shell awk '$$1 ~ /^[A-Za-z]/ { print $$1 }' datasets.txt)
DATASETS_SMALL = ego-Facebook ca-AstroPh com-DBLP

.PHONY: help data data-small

help:
	@echo "make data         download all the graphs in datasets.txt into $(DATA_DIR)/"
	@echo "make data-small   only $(DATASETS_SMALL)"

data: $(DATASETS:%=$(DATA_DIR)/%.txt)

data-small: $(DATASETS_SMALL:%=$(DATA_DIR)/%.txt)

$(DATA_DIR)/%.txt:
	DATA_DIR=$(DATA_DIR) ./scripts/download_datasets.sh $*