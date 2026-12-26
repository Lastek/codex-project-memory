#include "controller.h"
#include <string.h>

Decision step(const char *signal, const char *phase) {
    int idle = strcmp(phase, "idle") == 0;
    int settled = strcmp(phase, "settled") == 0;
    int ack = strcmp(signal, "ack") == 0;
    int timeout = strcmp(signal, "timeout") == 0;
    if ((!idle && !settled && strcmp(phase, "pending") != 0) ||
        (!ack && !timeout && strcmp(signal, "worker") != 0)) {
        return (Decision){NULL, 0};
    }
    if (ack || settled) {
        return (Decision){"settled", 0};
    }
    if (timeout) {
        return (Decision){"idle", 0};
    }
    return (Decision){"pending", idle};
}
