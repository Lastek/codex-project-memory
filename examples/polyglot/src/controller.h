#ifndef CONTROLLER_H
#define CONTROLLER_H

typedef struct {
    const char *phase;
    int sends;
} Decision;

/* Inputs are non-null. An unknown signal or phase returns a null phase. */
Decision step(const char *signal, const char *phase);

#endif
