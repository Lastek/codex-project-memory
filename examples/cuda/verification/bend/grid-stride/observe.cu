// Run the linked application kernel twice for each requested (blocks, threads, n).
#include "histogram.cuh"
#include <cstdlib>
#include <iostream>
#include <vector>

static void checked(cudaError_t status, const char* operation) {
    if (status != cudaSuccess) {
        std::cerr << operation << ": " << cudaGetErrorString(status) << '\n';
        std::exit(1);
    }
}

static void observe(unsigned blocks, unsigned threads, unsigned n) {
    // Element n and bin n are canaries. Even the intentional <= mutation is safe.
    const auto bytes = (n + 1) * sizeof(unsigned);
    std::vector<unsigned> host(n + 1);
    unsigned* samples = nullptr;
    checked(cudaMalloc(&samples, 3 * bytes), "allocate");
    unsigned* counts = samples + n + 1;
    unsigned* owners = counts + n + 1;
    auto emit = [&](const unsigned* source) {
        checked(cudaMemcpy(host.data(), source, bytes, cudaMemcpyDeviceToHost), "read results");
        for (auto value : host) std::cout << ' ' << value;
    };

    std::cout << blocks << ' ' << threads << ' ' << n;
    for (bool trace : {true, false}) {
        // Distinct bins expose omissions and duplicate visits. Seven shared bins
        // exercise the normal uninstrumented path under atomic contention.
        for (unsigned i = 0; i < n; ++i) host[i] = trace ? i : i % 7;
        host[n] = n;
        checked(cudaMemcpy(samples, host.data(), bytes, cudaMemcpyHostToDevice), "copy samples");
        checked(cudaMemset(counts, 0, bytes), "clear counts");
        checked(cudaMemset(owners, 0xff, bytes), "clear owners");
        histogram<<<blocks, threads>>>(samples, n, counts, trace ? owners : nullptr);
        checked(cudaGetLastError(), "launch histogram");
        checked(cudaDeviceSynchronize(), "execute histogram");
        emit(counts);
        if (trace) emit(owners);
    }
    std::cout << '\n';
    checked(cudaFree(samples), "free buffers");
}

int main() {
    cudaDeviceProp device{};
    checked(cudaGetDeviceProperties(&device, 0), "CUDA device 0");
    std::cerr << "GPU: " << device.name << '\n';
    unsigned blocks, threads, n;
    while (std::cin >> blocks >> threads >> n) {
        if (!blocks || blocks > 1024 || !threads || threads > 1024 || n > 65536) return 2;
        observe(blocks, threads, n);
    }
    return std::cin.eof() ? 0 : 2;
}
