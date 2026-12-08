#ifndef COUNT_H
#define COUNT_H

#include <stdint.h>

#include "graph.h"

//f gets only the forward neighbours of each vertex, so every edge once
//if by_degree = 1: from lower to higher degree, if by_dgree = 0: from lower to higher id
void orient(const struct graph *g, int by_degree, struct graph *f);

//triangles of f (made by orient), each counted once
uint64_t count_triangles(const struct graph *f);

//same count with OpenMP, threads and schedule from OMP_NUM_THREADS and OMP_SCHEDULE
//busy[i] gets the seconds thread i worked, so busy needs omp_get_max_threads() entries
uint64_t count_triangles_omp(const struct graph *f, double *busy);

#endif
