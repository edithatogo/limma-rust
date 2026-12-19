//! Bounded synthetic named-consumer workload for the inherited performance harness.
//! Reads the existing R-qualified fixtures; it is not a production ingestion API.
#[path = "../tests/common/mod.rs"]
mod common;

use common::matrix::Matrix;
use limma_core::consumer::{fit_named_contrasts, InputScale, NamedMatrix};
use std::error::Error;
use std::hint::black_box;
use std::io::Write;
use std::path::Path;
use std::time::Duration;

const REPEATS: usize = 64;
const COLUMNS: [&str; 16] = [
    "feature_id",
    "contrast_id",
    "estimate",
    "stdev_unscaled",
    "s2_post",
    "ordinary_se",
    "moderated_se",
    "df_residual",
    "df_total",
    "t",
    "p_value",
    "adj_p_value",
    "ci_lower",
    "ci_upper",
    "non_estimable",
    "input_scale",
];

fn named(matrix: &Matrix) -> NamedMatrix<'_> {
    NamedMatrix {
        data: &matrix.data,
        row_ids: &matrix.row_names,
        column_ids: &matrix.col_names,
    }
}

fn workload(input: &Path, mode: &str) -> Result<(Vec<u8>, Duration), Box<dyn Error>> {
    let delay = match mode {
        "normal" | "wrong-output" | "skipped-work" => Duration::ZERO,
        "slowdown" => Duration::from_millis(100),
        _ => return Err("unsupported performance control".into()),
    };
    let mut writer = csv::Writer::from_writer(Vec::new());
    writer.write_record(COLUMNS)?;
    if mode != "skipped-work" {
        let [y, x, contrasts] =
            ["input_log2.csv", "design.csv", "contrasts.csv"].map(|file| Matrix::read(input, file));
        let fit = || {
            fit_named_contrasts(
                named(&y),
                named(&x),
                named(&contrasts),
                InputScale::Log2Expression,
            )
        };
        let mut result = black_box(fit()?);
        for _ in 1..REPEATS {
            result = black_box(fit()?);
        }
        for row in &result.rows {
            writer.write_record([
                row.feature_id.to_owned(),
                row.contrast_id.to_owned(),
                row.estimate.to_string(),
                row.stdev_unscaled.to_string(),
                row.s2_post.to_string(),
                row.ordinary_se.to_string(),
                row.moderated_se.to_string(),
                row.df_residual.to_string(),
                row.df_total.to_string(),
                row.t.to_string(),
                row.p_value.to_string(),
                row.adj_p_value.to_string(),
                row.ci_lower.to_string(),
                row.ci_upper.to_string(),
                row.non_estimable.to_string(),
                InputScale::Log2Expression.as_str().to_owned(),
            ])?;
        }
    }
    writer.flush()?;
    let mut output = writer.into_inner()?;
    if mode == "wrong-output" {
        output.extend_from_slice(b"deliberate-wrong-output\n");
    }
    Ok((output, delay))
}

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() != 2 {
        return Err(
            "usage: benchmark_named FIXTURE_DIR normal|slowdown|wrong-output|skipped-work".into(),
        );
    }
    let mode = args[1].to_str().ok_or("invalid control encoding")?;
    let (output, delay) = workload(Path::new(&args[0]), mode)?;
    std::thread::sleep(delay);
    std::io::stdout().lock().write_all(&output)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_named_value_roundtrips_without_skipping_nonestimable_rows() {
        for case in ["complete", "missing"] {
            let input = common::validation_root().join("fresh-reference").join(case);
            let (raw, delay) = workload(&input, "normal").unwrap();
            assert_eq!(delay, Duration::ZERO);
            assert!(raw.len() < 65536);
            let [y, x, contrasts] = ["input_log2.csv", "design.csv", "contrasts.csv"]
                .map(|file| Matrix::read(&input, file));
            let expected = fit_named_contrasts(
                named(&y),
                named(&x),
                named(&contrasts),
                InputScale::Log2Expression,
            )
            .unwrap();
            let mut reader = csv::Reader::from_reader(raw.as_slice());
            assert_eq!(
                reader.headers().unwrap().iter().collect::<Vec<_>>(),
                COLUMNS
            );
            let records: Vec<_> = reader.records().map(Result::unwrap).collect();
            assert_eq!(records.len(), 192);
            assert_eq!(records.len(), expected.rows.len());
            for (record, row) in records.iter().zip(&expected.rows) {
                assert_eq!(&record[0], row.feature_id);
                assert_eq!(&record[1], row.contrast_id);
                for (text, value) in record.iter().skip(2).zip([
                    row.estimate,
                    row.stdev_unscaled,
                    row.s2_post,
                    row.ordinary_se,
                    row.moderated_se,
                    row.df_residual,
                    row.df_total,
                    row.t,
                    row.p_value,
                    row.adj_p_value,
                    row.ci_lower,
                    row.ci_upper,
                ]) {
                    let parsed: f64 = text.parse().unwrap();
                    if value.is_nan() {
                        assert!(parsed.is_nan());
                    } else {
                        assert_eq!(parsed.to_bits(), value.to_bits());
                    }
                }
                assert_eq!(&record[14], row.non_estimable.to_string());
                assert_eq!(&record[15], InputScale::Log2Expression.as_str());
            }
        }
    }

    #[test]
    fn controls_are_distinguishable_and_do_not_change_the_baseline() {
        let input = common::validation_root().join("fresh-reference/complete");
        let (normal, _) = workload(&input, "normal").unwrap();
        let (slow, delay) = workload(&input, "slowdown").unwrap();
        assert_eq!(normal, slow);
        assert_eq!(delay, Duration::from_millis(100));
        let (wrong, _) = workload(&input, "wrong-output").unwrap();
        assert_ne!(normal, wrong);
        assert!(wrong.ends_with(b"deliberate-wrong-output\n"));
        let (skipped, _) = workload(Path::new("must-not-be-read"), "skipped-work").unwrap();
        assert_eq!(skipped.iter().filter(|&&byte| byte == b'\n').count(), 1);
        assert_ne!(normal, skipped);
        assert!(workload(&input, "unapproved").is_err());
    }
}
