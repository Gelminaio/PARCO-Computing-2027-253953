#include <inttypes.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "count.h"
#include "graph.h"

//usage: chunks FILE degree|id
//times each row alone, then the heaviest chunk of rows gives the limit: speedup <= total / heaviest

int main(int argc, char **argv) {
    if (argc != 3 || (strcmp(argv[2], "degree") != 0 && strcmp(argv[2], "id") != 0)) {
        fprintf(stderr, "usage: %s FILE degree|id\n", argv[0]);
        return 1;
    }

    char name[256];
    const char *slash = strrchr(argv[1], '/');
    snprintf(name, sizeof name, "%s", slash != NULL ? slash + 1 : argv[1]);
    char *dot = strrchr(name, '.');
    if (dot != NULL)
        *dot = '\0';

    struct graph g, f;
    graph_load(&g, argv[1], NULL, NULL);
    orient(&g, strcmp(argv[2], "degree") == 0, &f);
    graph_free(&g);

    double *row = malloc(((size_t)f.n + 1) * sizeof *row);
    if (row == NULL) {
        fprintf(stderr, "out of memory\n");
        return 1;
    }
    uint64_t t = 0;
    double total = 0;
    for (uint32_t u = 0; u < f.n; u++) {
        double start = omp_get_wtime();
        t += count_rows(&f, u, u + 1);
        row[u] = omp_get_wtime() - start;
        total += row[u];
    }

    printf("#graph,order,chunk,first,last,seconds,total,limit,triangles\n");
    int sizes[] = {1, 16, 64, 256, 1024};
    for (int i = 0; i < 5 && f.n > 0; i++) {
        uint32_t c = sizes[i], best = 0;
        double heaviest = 0;
        for (uint32_t u = 0; u < f.n; u += c) {
            double sum = 0;
            for (uint32_t v = u; v < f.n && v < u + c; v++)
                sum += row[v];
            if (sum > heaviest) {
                heaviest = sum;
                best = u;
            }
        }
        uint32_t last = best + c - 1 < f.n ? best + c - 1 : f.n - 1;
        printf("%s,%s,%u,%u,%u,%.6f,%.6f,%.1f,%" PRIu64 "\n", name, argv[2], c, best, last, heaviest, total,
               heaviest > 0 ? total / heaviest : 0.0, t);
    }

    free(row);
    graph_free(&f);
    return 0;
}
