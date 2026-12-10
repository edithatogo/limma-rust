#!/usr/bin/env Rscript
# Isolated canonical oracle replay; incompatible runtime observations are retained.
# Run: Rscript --vanilla run_near_zero_reference.R FIXTURE_ROOT NEW_OUTPUT
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 2L)
if (file.exists(args[2])) stop("new output path required")
dir.create(args[2], recursive=TRUE)
script_arg <- grep("^--file=", commandArgs(), value=TRUE)
stopifnot(length(script_arg) == 1L)
script <- normalizePath(sub("^--file=", "", script_arg), mustWork=TRUE)
source(file.path(dirname(script), "reference_runtime.R"))
before <- canonical_reference_runtime(args[2], "runtime-before")
read_mat <- function(path) as.matrix(read.csv(path, row.names=1, check.names=FALSE))
write_mat <- function(x,path) {
    x <- as.matrix(x)
    row <- rownames(x)
    if (is.null(row)) row <- as.character(seq_len(nrow(x)))
    d <- data.frame(row=row, lapply(seq_len(ncol(x)), function(j) {
        ifelse(is.na(x[,j]), "NA", sprintf("%.17g",x[,j]))
    }), check.names=FALSE)
    names(d) <- c("row",colnames(x))
    write.csv(d,path,row.names=FALSE,quote=1)
}
for (id in c("balanced","near_collinear")) {
    source <- file.path(args[1],id)
    target <- file.path(args[2],id)
    dir.create(target)
    y <- read_mat(file.path(source,"input_log2.csv"))
    x <- read_mat(file.path(source,"design.csv"))
    c <- read_mat(file.path(source,"contrasts.csv"))
    stopifnot(identical(colnames(y),rownames(x)), identical(colnames(x),rownames(c)))
    # Preserve values as R actually received them, without changing the fixture.
    write_mat(y, file.path(target, "input_log2.csv"))
    write_mat(x, file.path(target, "design.csv"))
    write_mat(c, file.path(target, "contrasts.csv"))
    fit <- limma::lmFit(y,x)
    cf <- limma::contrasts.fit(fit,c)
    eb <- limma::eBayes(cf,robust=FALSE,trend=FALSE)
    write_mat(cbind(estimate=cf$coefficients[,1],stdev_unscaled=cf$stdev.unscaled[,1],
        s2_post=eb$s2.post,ordinary_se=cf$stdev.unscaled[,1]*fit$sigma,
        moderated_se=cf$stdev.unscaled[,1]*sqrt(eb$s2.post),df_residual=fit$df.residual,
        df_total=eb$df.total,t=eb$t[,1],p_value=eb$p.value[,1],
        adj_p_value=p.adjust(eb$p.value[,1],method="BH")),file.path(target,"oracle.csv"))
    write_mat(limma::topTable(eb,coef=1,number=Inf,sort.by="none",adjust.method="BH",confint=0.95),
        file.path(target,"toptable.csv"))
}
writeLines(capture.output(sessionInfo()),file.path(args[2],"session-info.txt"))
after <- canonical_reference_runtime(args[2], "runtime-after")
if (!identical(before, after)) stop("canonical runtime changed during reference execution")
