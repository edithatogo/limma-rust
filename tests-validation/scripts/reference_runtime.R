# Numerical identity for the existing Debian 13 canonical v1 oracle only.
# These hashes are retained in canonical-blas-rounding-2026-12-10.json.
validate_reference_runtime <- function(observed) {
    expected <- c(
        R="4.5.0", limma="3.68.5", statmod="1.5.2",
        BLAS_sha256="2b3fdbf8e9daa85ce62e449b9738cad4c8b50ba220342f51501c9ade19670895",
        LAPACK_sha256="7efae004d2cafae3d37c7690bbf3c1ad9e4cd01db01c125755d2db74f7a565b1",
        LAPACK_reported_version="3.12.0", BLAS_mapped="true", LAPACK_mapped="true",
        LD_PRELOAD=""
    )
    if (!all(names(expected) %in% names(observed)) ||
        !identical(unname(observed[names(expected)]), unname(expected))) {
        stop("canonical numerical runtime identity differs; reference not accepted")
    }
    if (!identical(basename(observed[["BLAS_path"]]), "libblas.so.3.12.1") ||
        !identical(basename(observed[["LAPACK_path"]]), "liblapack.so.3.12.1")) {
        stop("canonical Reference-BLAS/LAPACK library names differ")
    }
    invisible(TRUE)
}

canonical_reference_runtime <- function(directory, prefix) {
    if (.Platform$OS.type != "unix" || !file.exists("/proc/self/maps")) {
        stop("canonical runtime observation requires the documented Linux environment")
    }
    loadNamespace("limma")
    loadNamespace("statmod")
    info <- sessionInfo()
    paths <- c(BLAS=normalizePath(info$BLAS, mustWork=TRUE),
               LAPACK=normalizePath(La_library(), mustWork=TRUE))
    maps <- readLines("/proc/self/maps", warn=FALSE)
    mapped <- vapply(paths, function(path) any(endsWith(maps, paste0(" ", path))), FALSE)
    hash <- function(path) {
        result <- system2("sha256sum", shQuote(path), stdout=TRUE, stderr=TRUE)
        if (!is.null(attr(result, "status")) || length(result) != 1L ||
            !grepl("^[0-9a-f]{64}  ", result)) stop("cannot hash numerical library")
        substr(result, 1L, 64L)
    }
    observed <- c(
        R=as.character(getRversion()), limma=as.character(packageVersion("limma")),
        statmod=as.character(packageVersion("statmod")),
        BLAS_path=unname(paths[["BLAS"]]), LAPACK_path=unname(paths[["LAPACK"]]),
        BLAS_sha256=hash(paths[["BLAS"]]), LAPACK_sha256=hash(paths[["LAPACK"]]),
        LAPACK_reported_version=as.character(La_version()),
        BLAS_mapped=if (mapped[["BLAS"]]) "true" else "false",
        LAPACK_mapped=if (mapped[["LAPACK"]]) "true" else "false",
        LD_PRELOAD=Sys.getenv("LD_PRELOAD", unset="")
    )
    if (!dir.exists(directory)) dir.create(directory, recursive=TRUE)
    destinations <- file.path(directory, paste0(prefix, c(".tsv", "-maps.txt")))
    if (any(file.exists(destinations))) stop("fresh runtime evidence paths required")
    # Retain the observed failure before deciding whether any fitting may proceed.
    write.table(data.frame(key=names(observed), value=unname(observed)), destinations[1],
                sep="\t", row.names=FALSE, quote=TRUE)
    writeLines(maps, destinations[2])
    validate_reference_runtime(observed)
    observed
}
