#include "histogram.cuh"
#include <cstddef>

__global__ void histogram(const unsigned* samples, unsigned n,
                          unsigned* counts, unsigned* owners) {
    const std::size_t lane = std::size_t(blockIdx.x) * blockDim.x + threadIdx.x;
    const std::size_t stride = std::size_t(gridDim.x) * blockDim.x;
    for (std::size_t i = lane; i < n; i += stride) {
        atomicAdd(&counts[samples[i]], 1u);
        if (owners) atomicMin(&owners[i], static_cast<unsigned>(lane));
    }
}
