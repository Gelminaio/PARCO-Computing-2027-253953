#define _POSIX_C_SOURCE 200809L //for clock_gettime

#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#include "count.h"
#include "graph.h"

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3 || (argc == 3 && strcmp(argv[2], "degree") != 0 && strcmp(argv[2], "id") != 0)) {
        fprintf(stderr, "usage: %s FILE [degree|id]\n", argv[0]);
        return 1;
    }
    int by_degree = argc == 2 || strcmp(argv[2], "degree") == 0;

    struct graph g, f;
    double t0 = now();
    graph_load(&g, argv[1], NULL, NULL);
    double t1 = now();
    orient(&g, by_degree, &f);
    double t2 = now();
    uint64_t t = count_triangles(&f);
    double t3 = now();

    printf("n           %u\n", g.n);
    printf("m           %" PRIu64 "\n", g.m);
    printf("order       %s\n", by_degree ? "degree" : "id");
    printf("triangles   %" PRIu64 "\n", t);
    printf("load        %.2f s\n", t1 - t0);
    printf("orient      %.2f s\n", t2 - t1);
    printf("count       %.2f s\n", t3 - t2);

    graph_free(&f);
    graph_free(&g);
    return 0;
}
