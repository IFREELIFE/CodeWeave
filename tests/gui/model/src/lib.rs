//! Bounded, deterministic desktop command shared by three interactive shells.
pub const SAMPLE: &str = "18 24 6 12 0 31 5";
pub const READY: &str = "Ready to calculate";
pub const EXPECTED: &str = "96 units / 7 entries / Peak 31";

pub fn inspect(input: &str) -> Result<String, &'static str> {
    // Reject the complete request before parsing. Never calculate a truncated prefix.
    if input.len() > 4096 {
        return Err("Use at most 4096 UTF-8 bytes");
    }
    let mut total = 0_i64;
    let mut count = 0;
    let mut peak = 0;
    for token in input.split_whitespace() {
        let amount: i64 = token.parse().map_err(|_| "Expected whole numbers")?;
        if amount < 0 {
            return Err("Use nonnegative quantities");
        }
        total = total.checked_add(amount).ok_or("Total exceeds i64")?;
        peak = peak.max(amount);
        count += 1;
    }
    if count == 0 {
        return Err("Enter at least one quantity");
    }
    Ok(format!("{total} units / {count} entries / Peak {peak}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_zero_overflow_and_limit() {
        assert_eq!(inspect("0 0").unwrap(), "0 units / 2 entries / Peak 0");
        for bad in [
            "",
            "  ",
            "-3",
            "4.7",
            "9223372036854775807 1",
            "1 unknown 2",
        ] {
            assert!(inspect(bad).is_err(), "{bad:?}");
        }
        assert!(inspect(&"1 ".repeat(2048)).is_ok());
        assert!(inspect(&"1 ".repeat(2049)).is_err());
    }

    #[test]
    fn canonical_sample_and_whitespace() {
        assert_eq!(inspect(SAMPLE).unwrap(), EXPECTED);
        assert_eq!(inspect("18\n24\t6 12 0 31\u{3000}5").unwrap(), EXPECTED);
    }
}
