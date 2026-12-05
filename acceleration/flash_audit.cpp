#include <musa_runtime_api.h>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>

using Init = int (*)();
using Call = int (*)(const void *, const void *, const void *, float *, int, int, int, musaStream_t);
using Error = const char *(*)();

static thread_local Call flash_call = nullptr;
static thread_local Error flash_error = nullptr;
static thread_local unsigned sequence = 0;

extern "C" int init() {
    if (flash_call) return 0;
    const char *file = std::getenv("H3_FUSED_IMPL");
    if (!file) return 1;
    void *module = dlopen(file, RTLD_NOW | RTLD_LOCAL);
    if (!module) {
        std::fprintf(stderr,"[h3-fused-audit] %s\n", dlerror());
        return 1;
    }
    auto initialize = reinterpret_cast<Init>(dlsym(module, "init"));
    auto launch = reinterpret_cast<Call>(dlsym(module, "call"));
    flash_error = reinterpret_cast<Error>(dlsym(module, "get_last_error"));
    if (!initialize || !launch || initialize()) return 1;
    flash_call = launch;
    return 0;
}

extern "C" const char *get_last_error() {
    return flash_error ? flash_error() : "isolated muDNN bridge unavailable";
}

extern "C" int call(const void *q, const void *k, const void *v, float *out,
                    int heads, int queries, int keys, musaStream_t stream) {
    if (init()) return 1;
    int result = flash_call(q, k, v, out, heads, queries, keys, stream);
    std::fprintf(stderr,"[h3-fused-audit] call=%u heads=%d q=%d k=%d status=%d\n",
                 ++sequence, heads, queries, keys, result);
    return result;
}
