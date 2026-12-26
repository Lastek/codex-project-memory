#pragma once
#include <cuda_runtime.h>

// Each sample names a valid bin. The caller zeroes counts before a new histogram.
// For diagnostics only, pass n entries initialized to UINT_MAX to record owners.
// Use a 1D launch with grid width fitting in unsigned.
__global__ void histogram(const unsigned* samples, unsigned n,
                          unsigned* counts, unsigned* owners = nullptr);
