#include "controller.h"
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc < 3) {
        return 2;
    }
    const char *phase = argv[1];
    int sends = 0;
    for (int i = 2; i < argc; ++i) {
        Decision output = step(argv[i], phase);
        if (!output.phase) {
            fprintf(stderr, "C step rejected %s %s\n", argv[i], phase);
            return 1;
        }
        phase = output.phase;
        sends += output.sends;
    }
    printf("%s %d\n", phase, sends);
    return 0;
}
