#[repr(C)]
pub struct Quote {
    pub cents: i64,
    pub status: i32,
}

#[unsafe(no_mangle)]
pub extern "C" fn quote(unit: i64, count: u32) -> Quote {
    if unit < 0 || count == 0 {
        return Quote {
            cents: 0,
            status: 1,
        };
    }
    match unit.checked_mul(i64::from(count)) {
        Some(cents) => Quote { cents, status: 0 },
        None => Quote {
            cents: 0,
            status: 2,
        },
    }
}
