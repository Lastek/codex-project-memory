#include "controller.h"
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc != 3) {
        return 2;
    }
    Decision output = step(argv[1], argv[2]);
    if (!output.phase) {
        fprintf(stderr, "C step rejected %s %s\n", argv[1], argv[2]);
        return 1;
    }
    printf("%s %d\n", output.phase, output.sends);
    return 0;
}
