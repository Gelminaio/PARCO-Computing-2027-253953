#define _POSIX_C_SOURCE 200809L //for clock_gettime

#include <inttypes.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "count.h"
#include "graph.h"

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
}

static const char *schedule_name(omp_sched_t kind) {
    switch (kind & ~omp_sched_monotonic) {
    case omp_sched_static:
        return "static";
    case omp_sched_dynamic:
        return "dynamic";
    case omp_sched_guided:
        return "guided";
    default:
        return "auto";
    }
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3 || (argc == 3 && strcmp(argv[2], "degree") != 0 && strcmp(argv[2], "id") != 0)) {
        fprintf(stderr, "usage: %s FILE [degree|id]\n", argv[0]);
        return 1;
    }
    int by_degree = argc == 2 || strcmp(argv[2], "degree") == 0;

    //our default schedule, OMP_SCHEDULE can change it
    if (getenv("OMP_SCHEDULE") == NULL)
        omp_set_schedule(omp_sched_dynamic, 64);
    omp_sched_t kind;
    int chunk;
    omp_get_schedule(&kind, &chunk);
    int threads = omp_get_max_threads();
    double *busy = calloc(threads, sizeof *busy);
    if (busy == NULL) {
        fprintf(stderr, "out of memory\n");
        return 1;
    }

    struct graph g, f;
    double t0 = now();
    graph_load(&g, argv[1], NULL, NULL);
    double t1 = now();
    orient(&g, by_degree, &f);
    double t2 = now();
    uint64_t t = count_triangles_omp(&f, busy);
    double t3 = now();

    //imbalance: time of the busiest thread over the mean, 1 is perfect
    double max = 0, sum = 0;
    for (int i = 0; i < threads; i++) {
        sum += busy[i];
        if (busy[i] > max)
            max = busy[i];
    }

    printf("n           %u\n", g.n);
    printf("m           %" PRIu64 "\n", g.m);
    printf("order       %s\n", by_degree ? "degree" : "id");
    printf("threads     %d\n", threads);
    printf("schedule    %s,%d\n", schedule_name(kind), chunk);
    printf("triangles   %" PRIu64 "\n", t);
    printf("load        %.2f s\n", t1 - t0);
    printf("orient      %.2f s\n", t2 - t1);
    printf("count       %.2f s\n", t3 - t2);
    printf("imbalance   %.2f\n", sum > 0 ? max / (sum / threads) : 1.0);

    free(busy);
    graph_free(&f);
    graph_free(&g);
    return 0;
}
