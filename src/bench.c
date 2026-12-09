#include <inttypes.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "count.h"
#include "graph.h"

//usage: bench FILE degree|id THREADS [RUNS]
//loads FILE once, then times orient and the count many times and prints one csv line per run
//THREADS is a list like seq,1,2,4: seq is count_triangles, a number is count_triangles_omp with that many threads
//every setting runs once to warm up (run 0) and then RUNS times, 10 if not given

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

static const char *bind_name(omp_proc_bind_t bind) {
    switch (bind) {
    case omp_proc_bind_false:
        return "false";
    case omp_proc_bind_true:
        return "true";
    case omp_proc_bind_close:
        return "close";
    case omp_proc_bind_spread:
        return "spread";
    default:
        return "primary";
    }
}

int main(int argc, char **argv) {
    int runs = argc == 5 ? atoi(argv[4]) : 10;
    if (argc < 4 || argc > 5 || runs < 1 || (strcmp(argv[2], "degree") != 0 && strcmp(argv[2], "id") != 0)) {
        fprintf(stderr, "usage: %s FILE degree|id THREADS [RUNS]\n", argv[0]);
        return 1;
    }
    const char *order = argv[2];

    //graph name: the file name without folders and .txt
    char name[256];
    const char *slash = strrchr(argv[1], '/');
    snprintf(name, sizeof name, "%s", slash != NULL ? slash + 1 : argv[1]);
    char *dot = strrchr(name, '.');
    if (dot != NULL)
        *dot = '\0';

    //same default schedule as tc_omp
    if (getenv("OMP_SCHEDULE") == NULL)
        omp_set_schedule(omp_sched_dynamic, 64);
    omp_sched_t kind;
    int chunk;
    omp_get_schedule(&kind, &chunk);
    const char *bind = bind_name(omp_get_proc_bind());

    printf("#%s %s, schedule %s,%d, bind %s, %d places, %d runs\n",
           name, order, schedule_name(kind), chunk, bind, omp_get_num_places(), runs);
    printf("#graph,order,step,schedule,chunk,bind,threads,run,seconds,imbalance,triangles\n");

    struct graph g, f;
    double start = omp_get_wtime();
    graph_load(&g, argv[1], NULL, NULL);
    printf("%s,%s,load,-,-,-,1,1,%.6f,-,-\n", name, order, omp_get_wtime() - start);

    //orient is preprocessing too, so it is timed like the count
    for (int r = 0; r <= runs; r++) {
        if (r > 0)
            graph_free(&f);
        start = omp_get_wtime();
        orient(&g, strcmp(order, "degree") == 0, &f);
        printf("%s,%s,orient,-,-,-,1,%d,%.6f,-,-\n", name, order, r, omp_get_wtime() - start);
    }
    graph_free(&g);

    uint64_t first = 0;
    int counted = 0;
    for (char *p = strtok(argv[3], ","); p != NULL; p = strtok(NULL, ",")) {
        int seq = strcmp(p, "seq") == 0;
        int threads = seq ? 1 : atoi(p);
        if (threads < 1) {
            fprintf(stderr, "bad thread count %s\n", p);
            return 1;
        }
        double *busy = calloc(threads, sizeof *busy);
        if (busy == NULL) {
            fprintf(stderr, "out of memory\n");
            return 1;
        }
        omp_set_num_threads(threads);

        for (int r = 0; r <= runs; r++) {
            start = omp_get_wtime();
            uint64_t t = seq ? count_triangles(&f) : count_triangles_omp(&f, busy);
            double seconds = omp_get_wtime() - start;

            //every run must find the same triangles
            if (counted && t != first) {
                fprintf(stderr, "%s: %s run %d found %" PRIu64 " triangles, the first run %" PRIu64 "\n",
                        name, p, r, t, first);
                return 1;
            }
            first = t;
            counted = 1;

            if (seq) {
                printf("%s,%s,seq,-,-,-,1,%d,%.6f,-,%" PRIu64 "\n", name, order, r, seconds, t);
            } else {
                //imbalance: busiest thread over the mean, like tc_omp
                double max = 0, sum = 0;
                for (int i = 0; i < threads; i++) {
                    sum += busy[i];
                    if (busy[i] > max)
                        max = busy[i];
                }
                printf("%s,%s,omp,%s,%d,%s,%d,%d,%.6f,%.3f,%" PRIu64 "\n", name, order, schedule_name(kind), chunk,
                       bind, threads, r, seconds, sum > 0 ? max / (sum / threads) : 1.0, t);
            }
            fflush(stdout);
        }
        free(busy);
    }

    graph_free(&f);
    return 0;
}
