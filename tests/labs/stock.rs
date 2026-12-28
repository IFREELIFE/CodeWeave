use std::env;
use std::process::ExitCode;
use tokio::sync::{Barrier, Mutex};

async fn take(balance: &Mutex<u32>, qty: u32, start: &Barrier) -> Result<(), &'static str> {
    start.wait().await;
    if qty == 0 {
        return Err("invalid");
    }
    let mut guard = balance.lock().await;
    *guard = guard.checked_sub(qty).ok_or("underflow")?;
    Ok(())
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let balance = Mutex::new(5);
    let start = Barrier::new(1);
    for arg in env::args().skip(1) {
        let result = match arg.parse::<u32>() {
            Ok(qty) => take(&balance, qty, &start).await,
            Err(_) => Err("invalid"),
        };
        if let Err(reason) = result {
            eprintln!("{reason}");
            return ExitCode::FAILURE;
        }
    }
    println!("{{\"left\":{}}}", balance.into_inner());
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::time::{timeout, Duration};

    #[tokio::test]
    async fn bounded_queue_drains_on_shutdown() {
        use tokio::sync::mpsc;
        let (tx, mut rx) = mpsc::channel(1);
        tx.try_send(4u32).unwrap();
        assert!(matches!(tx.try_send(1), Err(mpsc::error::TrySendError::Full(1))));
        rx.close();
        assert!(matches!(tx.try_send(1), Err(mpsc::error::TrySendError::Closed(1))));
        assert_eq!(rx.recv().await, Some(4));
        assert_eq!(rx.recv().await, None);
    }

    #[tokio::test]
    async fn contention() {
        let balance = Mutex::new(5);
        let start = Barrier::new(2);
        let (a, b) = timeout(Duration::from_secs(2), async {
            tokio::join!(take(&balance, 4, &start), take(&balance, 4, &start))
        })
        .await
        .unwrap();
        assert!(matches!(
            (a, b),
            (Ok(()), Err("underflow")) | (Err("underflow"), Ok(()))
        ));
        assert_eq!(balance.into_inner(), 1);
    }

    #[tokio::test]
    async fn cancelled_wait_leaves_balance_unchanged() {
        let balance = Mutex::new(5);
        let start = Barrier::new(1);
        let held = balance.lock().await;
        let request = take(&balance, 1, &start);
        tokio::select! {
            biased;
            _ = request => panic!("lock should be held"),
            _ = std::future::ready(()) => {}
        }
        drop(held);
        assert_eq!(balance.into_inner(), 5);
    }
}
