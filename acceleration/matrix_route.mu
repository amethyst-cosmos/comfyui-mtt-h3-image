#include <mublas.h>
#include <musa_fp16.h>
#include <musa_bf16.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <dlfcn.h>

namespace {
using Gemm = mublasStatus (*)(mublasHandle_t, mublasOperation_t, mublasOperation_t,
    int, int, int, const void *, const void *, musaDataType_t, int, const void *, musaDataType_t,
    int, const void *, void *, musaDataType_t, int, mublasComputeType_t, mublasGemmAlgo_t);

Gemm original_ex() {
    static auto fn = reinterpret_cast<Gemm>(dlsym(RTLD_NEXT,
        "_Z12mublasGemmExP15_mublasHandle_t17mublasOperation_tS1_iiiPKvS3_14musaDataType_tiS3_S4_iS3_PvS4_i19mublasComputeType_t16mublasGemmAlgo_t"));
    return fn;
}

struct Matrix {
    mublasHandle_t handle;
    mublasOperation_t ta, tb;
    int m, n, k;
    const void *alpha, *a;
    int lda;
    const void *b;
    int ldb;
    const void *beta;
    void *c;
    int ldc;

    std::string key() const {
        char data[120];
        std::snprintf(data, sizeof(data), "%d,%d,%d,%d,%d,%d,%d,%d", ta, tb, m, n, k, lda, ldb, ldc);
        return data;
    }
};

struct Buffer {
    void *ptr = nullptr;
    size_t size = 0;
    bool grow(size_t requested) {
        if (size >= requested) return true;
        if (ptr && musaFree(ptr) != musaSuccess) return false;
        ptr = nullptr;
        size = 0;
        if (musaMalloc(&ptr, requested) != musaSuccess) return false;
        size = requested;
        return true;
    }
};

template <bool BF16>
__global__ void cast_compact(const float *src, void *output, int rows, int cols, int ld) {
    const size_t size = static_cast<size_t>(rows) * cols;
    const size_t i = static_cast<size_t>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (i >= size) return;
    const float value = src[(i / rows) * ld + (i % rows)];
    if constexpr (BF16) static_cast<__mt_bfloat16 *>(output)[i] = __float2bfloat16(value);
    else static_cast<half *>(output)[i] = __float2half_rn(value);
}

mublasStatus cast_gemm(const Matrix &x, bool bf16) {
    thread_local Buffer a, b;
    musaStream_t stream = nullptr;
    if (mublasGetStream(x.handle, &stream) != MUBLAS_STATUS_SUCCESS) return MUBLAS_STATUS_NOT_SUPPORTED;
    const int ar = x.ta == MUBLAS_OP_N ? x.m : x.k;
    const int ac = x.ta == MUBLAS_OP_N ? x.k : x.m;
    const int br = x.tb == MUBLAS_OP_N ? x.k : x.n;
    const int bc = x.tb == MUBLAS_OP_N ? x.n : x.k;
    const size_t size_a = static_cast<size_t>(ar) * ac;
    const size_t size_b = static_cast<size_t>(br) * bc;
    if (!a.grow(size_a * 2) || !b.grow(size_b * 2)) return MUBLAS_STATUS_ALLOC_FAILED;
    if (bf16) {
        cast_compact<true><<<(size_a + 255) / 256, 256, 0, stream>>>(static_cast<const float *>(x.a), a.ptr, ar, ac, x.lda);
        cast_compact<true><<<(size_b + 255) / 256, 256, 0, stream>>>(static_cast<const float *>(x.b), b.ptr, br, bc, x.ldb);
    } else {
        cast_compact<false><<<(size_a + 255) / 256, 256, 0, stream>>>(static_cast<const float *>(x.a), a.ptr, ar, ac, x.lda);
        cast_compact<false><<<(size_b + 255) / 256, 256, 0, stream>>>(static_cast<const float *>(x.b), b.ptr, br, bc, x.ldb);
    }
    if (musaGetLastError() != musaSuccess) return MUBLAS_STATUS_EXECUTION_FAILED;
    const auto type = bf16 ? MUSA_R_16BF : MUSA_R_16F;
    return original_ex()(x.handle, x.ta, x.tb, x.m, x.n, x.k, x.alpha, a.ptr, type, ar,
                          b.ptr, type, br, x.beta, x.c, MUSA_R_32F, x.ldc,
                          MUBLAS_COMPUTE_32F, MUBLAS_GEMM_DEFAULT_TENSOR_OP);
}

void record(const Matrix &x, const char *api, const char *mode, int status) {
    const char *path = std::getenv("H3_MATRIX_LOG");
    if (!path) return;
    FILE *f = std::fopen(path, "a");
    if (!f) return;
    std::fprintf(f, "%s\t%s\t%s\t%d\n", x.key().c_str(), api, mode, status);
    std::fclose(f);
}

bool candidate(const Matrix &x, const char *api, mublasStatus &status) {
    if (x.m < 2048 || x.n < 2048 || x.k < 512) return false;
    const char *mode = std::getenv("H3_MATRIX_MODE");
    const char *filter = std::getenv("H3_MATRIX_SHAPES");
    if (!mode || !filter || (std::string(";") + filter + ";").find(";" + x.key() + ";") == std::string::npos) {
        record(x, api, "baseline", 0);
        return false;
    }
    const std::string policy(mode);
    if (policy == "cast-f16" || policy == "cast-bf16") {
        status = cast_gemm(x, policy == "cast-bf16");
    } else if (policy == "tf32" || policy == "fast-f16" || policy == "fast-bf16") {
        auto compute = policy == "tf32" ? MUBLAS_COMPUTE_32F_FAST_TF32 :
                       policy == "fast-f16" ? MUBLAS_COMPUTE_32F_FAST_16F : MUBLAS_COMPUTE_32F_FAST_16BF;
        status = original_ex()(x.handle, x.ta, x.tb, x.m, x.n, x.k, x.alpha, x.a, MUSA_R_32F,
                               x.lda, x.b, MUSA_R_32F, x.ldb, x.beta, x.c, MUSA_R_32F, x.ldc,
                               compute, MUBLAS_GEMM_DEFAULT_TENSOR_OP);
    } else {
        return false;
    }
    record(x, api, mode, int(status));
    return true;
}
}

extern "C" mublasStatus mublasSgemm(mublasHandle_t handle, mublasOperation_t ta, mublasOperation_t tb,
                                    int m, int n, int k, const float *alpha, const float *a, int lda,
                                    const float *b, int ldb, const float *beta, float *c, int ldc) {
    static auto original = reinterpret_cast<decltype(&mublasSgemm)>(dlsym(RTLD_NEXT, "mublasSgemm"));
    mublasStatus status;
    if (candidate({handle,ta,tb,m,n,k,alpha,a,lda,b,ldb,beta,c,ldc}, "sgemm", status)) return status;
    return original(handle,ta,tb,m,n,k,alpha,a,lda,b,ldb,beta,c,ldc);
}

mublasStatus mublasGemmEx(mublasHandle_t handle, mublasOperation_t ta, mublasOperation_t tb,
    int m, int n, int k, const void *alpha, const void *a, musaDataType_t at, int lda,
    const void *b, musaDataType_t bt, int ldb, const void *beta, void *c, musaDataType_t ct,
    int ldc, mublasComputeType_t compute, mublasGemmAlgo_t algo) {
    mublasStatus status;
    if (at == MUSA_R_32F && bt == MUSA_R_32F && ct == MUSA_R_32F &&
        candidate({handle,ta,tb,m,n,k,alpha,a,lda,b,ldb,beta,c,ldc}, "gemmex", status)) return status;
    return original_ex()(handle,ta,tb,m,n,k,alpha,a,at,lda,b,bt,ldb,beta,c,ct,ldc,compute,algo);
}
