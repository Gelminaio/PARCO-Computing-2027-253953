#define _POSIX_C_SOURCE 200809L //for getline

#include <ctype.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "graph.h"

struct pair {
    uint32_t a, b;
};

static void *check_alloc(void *p) {
    if (p == NULL) {
        fprintf(stderr, "out of memory\n");
        exit(EXIT_FAILURE);
    }
    return p;
}

static int cmp_u32(const void *x, const void *y) {
    uint32_t a = *(const uint32_t *)x;
    uint32_t b = *(const uint32_t *)y;
    return (a > b) - (a < b);
}

void graph_load(struct graph *g, const char *path, uint64_t *lines, uint64_t *loops) {
    FILE *f = fopen(path, "r");
    if (f == NULL) {
        perror(path);
        exit(EXIT_FAILURE);
    }

    //read all the pairs, self-loops included (some vertices have only self-loops)
    size_t cap = 1 << 20, len = 0;
    struct pair *pairs = check_alloc(malloc(cap * sizeof *pairs));
    uint32_t maxid = 0;
    uint64_t lineno = 0, nloops = 0;
    char *line = NULL;
    size_t linecap = 0;

    while (getline(&line, &linecap, f) != -1) {
        lineno++;
        char *p = line;
        while (isspace((unsigned char)*p))
            p++;
        if (*p == '\0' || *p == '#')
            continue;

        char *end1, *end2;
        unsigned long a = strtoul(p, &end1, 10);
        unsigned long b = strtoul(end1, &end2, 10);
        char *rest = end2;
        while (isspace((unsigned char)*rest))
            rest++;
        if (end1 == p || end2 == end1 || *rest != '\0' || a >= UINT32_MAX || b >= UINT32_MAX) {
            fprintf(stderr, "%s:%" PRIu64 ": expected two vertex ids\n", path, lineno);
            exit(EXIT_FAILURE);
        }

        if (len == cap) {
            cap *= 2;
            pairs = check_alloc(realloc(pairs, cap * sizeof *pairs));
        }
        pairs[len].a = a;
        pairs[len].b = b;
        len++;
        if (a == b)
            nloops++;
        if (a > maxid)
            maxid = a;
        if (b > maxid)
            maxid = b;
    }
    if (ferror(f)) {
        perror(path);
        exit(EXIT_FAILURE);
    }
    free(line);
    fclose(f);

    //renumber the ids to 0...n-1
    uint32_t *id = check_alloc(calloc((size_t)maxid + 1, sizeof *id));
    for (size_t k = 0; k < len; k++) {
        id[pairs[k].a] = 1;
        id[pairs[k].b] = 1;
    }
    uint32_t n = 0;
    for (size_t x = 0; x <= maxid; x++)
        if (id[x])
            id[x] = n++;

    //build the CSR (both directions, no self-loops)
    uint64_t *pos = check_alloc(calloc(n, sizeof *pos));
    for (size_t k = 0; k < len; k++) {
        uint32_t u = id[pairs[k].a], v = id[pairs[k].b];
        if (u != v) {
            pos[u]++;
            pos[v]++;
        }
    }
    uint64_t *row_ptr = check_alloc(malloc(((size_t)n + 1) * sizeof *row_ptr));
    row_ptr[0] = 0;
    for (uint32_t u = 0; u < n; u++) {
        row_ptr[u + 1] = row_ptr[u] + pos[u];
        pos[u] = row_ptr[u];
    }
    uint32_t *col = check_alloc(malloc(row_ptr[n] * sizeof *col));
    for (size_t k = 0; k < len; k++) {
        uint32_t u = id[pairs[k].a], v = id[pairs[k].b];
        if (u != v) {
            col[pos[u]++] = v;
            col[pos[v]++] = u;
        }
    }
    free(pairs);
    free(id);
    free(pos);

    //sort each row and remove repeats in place (rows only move left)
    uint64_t w = 0;
    for (uint32_t u = 0; u < n; u++) {
        uint64_t s = row_ptr[u], t = row_ptr[u + 1];
        row_ptr[u] = w;
        qsort(col + s, t - s, sizeof *col, cmp_u32);
        for (uint64_t k = s; k < t; k++)
            if (w == row_ptr[u] || col[k] != col[w - 1])
                col[w++] = col[k];
    }
    row_ptr[n] = w;

    g->n = n;
    g->m = w / 2;
    g->row_ptr = row_ptr;
    g->col = col;
    if (lines != NULL)
        *lines = len;
    if (loops != NULL)
        *loops = nloops;
}

//v is in row u iff u is in row v
static int symmetric(const struct graph *g) {
    uint64_t *c = check_alloc(malloc((size_t)g->n * sizeof *c));
    memcpy(c, g->row_ptr, (size_t)g->n * sizeof *c);
    int ok = 1;
    for (uint32_t u = 0; u < g->n && ok; u++) {
        for (uint64_t k = g->row_ptr[u]; k < g->row_ptr[u + 1] && ok; k++) {
            uint32_t v = g->col[k];
            ok = c[v] < g->row_ptr[v + 1] && g->col[c[v]] == u;
            c[v]++;
        }
    }
    free(c);
    return ok;
}

int graph_check(const struct graph *g) {
    uint32_t n = g->n;
    const uint64_t *row_ptr = g->row_ptr;
    const uint32_t *col = g->col;

    if (row_ptr[0] != 0 || row_ptr[n] != 2 * g->m) {
        fprintf(stderr, "check: row_ptr[0] or row_ptr[n] is wrong\n");
        return -1;
    }
    for (uint32_t u = 0; u < n; u++) {
        if (row_ptr[u + 1] < row_ptr[u]) {
            fprintf(stderr, "check: row_ptr decreases at %u\n", u);
            return -1;
        }
    }

    for (uint32_t u = 0; u < n; u++) {
        for (uint64_t k = row_ptr[u]; k < row_ptr[u + 1]; k++) {
            uint32_t v = col[k];
            if (v >= n || v == u || (k > row_ptr[u] && v <= col[k - 1])) {
                fprintf(stderr, "check: row %u is wrong at neighbour %u\n", u, v);
                return -1;
            }
        }
    }

    if (!symmetric(g)) {
        fprintf(stderr, "check: the graph is not symmetric\n");
        return -1;
    }
    return 0;
}

void graph_free(struct graph *g) {
    free(g->row_ptr);
    free(g->col);
    g->row_ptr = NULL;
    g->col = NULL;
    g->n = 0;
    g->m = 0;
}
