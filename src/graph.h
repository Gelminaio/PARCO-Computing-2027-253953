#ifndef GRAPH_H
#define GRAPH_H

#include <stdint.h>

struct graph {
    uint32_t n; //vertices
    uint64_t m; //undirected edges
    uint64_t *row_ptr; //n+1 entries
    uint32_t *col; //2m entries
};

// exits on errors, lines and loops may be NULL
void graph_load(struct graph *g, const char *path, uint64_t *lines, uint64_t *loops);

// returns 0 if the CSR is fine
int graph_check(const struct graph *g);

void graph_free(struct graph *g);

#endif