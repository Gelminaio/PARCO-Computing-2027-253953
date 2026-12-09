#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

#include "count.h"

static void *check_alloc(void *p) {
    if (p == NULL) {
        fprintf(stderr, "out of memory\n");
        exit(EXIT_FAILURE);
    }
    return p;
}

//1 if u comes before v: lower degree first, ties by id
static int before(const struct graph *g, int by_degree, uint32_t u, uint32_t v) {
    if (by_degree) {
        uint64_t du = g->row_ptr[u + 1] - g->row_ptr[u];
        uint64_t dv = g->row_ptr[v + 1] - g->row_ptr[v];
        if (du != dv)
            return du < dv;
    }
    return u < v;
}

void orient(const struct graph *g, int by_degree, struct graph *f) {
    uint64_t *row_ptr = check_alloc(malloc(((size_t)g->n + 1) * sizeof *row_ptr));
    uint32_t *col = check_alloc(malloc(g->m * sizeof *col));

    //keep v in row u only if u comes before v, the rows stay sorted
    uint64_t w = 0;
    for (uint32_t u = 0; u < g->n; u++) {
        row_ptr[u] = w;
        for (uint64_t k = g->row_ptr[u]; k < g->row_ptr[u + 1]; k++)
            if (before(g, by_degree, u, g->col[k]))
                col[w++] = g->col[k];
    }
    row_ptr[g->n] = w;

    f->n = g->n;
    f->m = w;
    f->row_ptr = row_ptr;
    f->col = col;
}

//how many values two sorted lists have in common
static uint64_t merge_count(const uint32_t *a, uint64_t p, const uint32_t *b, uint64_t q) {
    uint64_t i = 0, j = 0, c = 0;
    while (i < p && j < q) {
        if (a[i] < b[j]) {
            i++;
        } else if (a[i] > b[j]) {
            j++;
        } else {
            c++;
            i++;
            j++;
        }
    }
    return c;
}

uint64_t count_rows(const struct graph *f, uint32_t first, uint32_t last) {
    uint64_t t = 0;
    for (uint32_t u = first; u < last; u++) {
        const uint32_t *a = f->col + f->row_ptr[u];
        uint64_t p = f->row_ptr[u + 1] - f->row_ptr[u];
        //each triangle u v w is found once, here: w is in both rows
        for (uint64_t k = 0; k < p; k++) {
            uint32_t v = a[k];
            t += merge_count(a, p, f->col + f->row_ptr[v], f->row_ptr[v + 1] - f->row_ptr[v]);
        }
    }
    return t;
}

uint64_t count_triangles(const struct graph *f) {
    return count_rows(f, 0, f->n);
}

uint64_t count_triangles_omp(const struct graph *f, double *busy) {
    uint64_t t = 0;
    //f and busy are shared, every thread gets its own t and at the end they are added up
    #pragma omp parallel default(none) shared(f, busy) reduction(+:t)
    {
        double start = omp_get_wtime();
        //f is only read, so the vertices can go to any thread
        #pragma omp for schedule(runtime) nowait
        //same for of count_triangles
        for (uint32_t u = 0; u < f->n; u++) {
            const uint32_t *a = f->col + f->row_ptr[u];
            uint64_t p = f->row_ptr[u + 1] - f->row_ptr[u];
            for (uint64_t k = 0; k < p; k++) {
                uint32_t v = a[k];
                t += merge_count(a, p, f->col + f->row_ptr[v], f->row_ptr[v + 1] - f->row_ptr[v]);
            }
        }
        busy[omp_get_thread_num()] = omp_get_wtime() - start;
    }
    return t;
}
