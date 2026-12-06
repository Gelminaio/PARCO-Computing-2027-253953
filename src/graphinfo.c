#define _POSIX_C_SOURCE 200809L //for clock_gettime

#include <inttypes.h>
#include <stdio.h>
#include <time.h>

#include "graph.h"

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s FILE\n", argv[0]);
        return 1;
    }

    struct graph g;
    uint64_t lines, loops;
    double t0 = now();
    graph_load(&g, argv[1], &lines, &loops);
    double t1 = now();
    int ok = graph_check(&g) == 0;
    double t2 = now();

    uint64_t dmin = 0, dmax = 0;
    for (uint32_t u = 0; u < g.n; u++) {
        uint64_t d = g.row_ptr[u + 1] - g.row_ptr[u];
        if (u == 0 || d < dmin)
            dmin = d;
        if (d > dmax)
            dmax = d;
    }

    printf("edge lines  %" PRIu64 " (%" PRIu64 " self-loops)\n", lines, loops);
    printf("n           %u\n", g.n);
    printf("m           %" PRIu64 "\n", g.m);
    printf("degree      min %" PRIu64 ", avg %.2f, max %" PRIu64 "\n",
           dmin, g.n > 0 ? 2.0 * g.m / g.n : 0.0, dmax);
    printf("load        %.2f s\n", t1 - t0);
    printf("checks      %s (%.2f s)\n", ok ? "ok" : "FAILED", t2 - t1);

    graph_free(&g);
    return ok ? 0 : 1;
}
