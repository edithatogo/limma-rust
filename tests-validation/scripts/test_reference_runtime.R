# Actual R harness; altered observations below are simulated negative controls.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 2L)
source(file.path(args[1], "reference_runtime.R"))
observed <- canonical_reference_runtime(args[2], "test-observed")
validate_reference_runtime(observed)
reject <- function(value, label) {
    result <- tryCatch({ validate_reference_runtime(value); FALSE }, error=function(e) TRUE)
    if (!result) stop(paste("accepted altered runtime:", label))
}
for (key in c("R", "limma", "statmod", "BLAS_sha256", "LAPACK_sha256")) {
    changed <- observed
    changed[[key]] <- "unqualified"
    reject(changed, key)
}
changed <- observed
changed[["BLAS_path"]] <- "/usr/lib/libopenblas.so.0"
reject(changed, "different BLAS implementation")
changed <- observed
changed[["LD_PRELOAD"]] <- "/unqualified/provider.so"
reject(changed, "preloaded symbol provider")
changed <- observed
changed[["BLAS_mapped"]] <- "false"
reject(changed, "reported library not mapped")
changed <- observed
changed[["LAPACK_reported_version"]] <- "3.12.1"
reject(changed, "different reported LAPACK version")
cat("Canonical runtime actual observation and nine altered-observation controls passed\n")
