use std::time::Duration;
use tokio::sync::mpsc;

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), &'static str> {
    let mut args = std::env::args().skip(1);
    let mut jobs = Vec::new();
    for value in args.by_ref().take(65) {
        let parts: Vec<_> = value.split(':').collect();
        if parts.len() != 2 || jobs.len() == 64 {
            return Err("format");
        }
        let n = parts[0].parse::<u32>().map_err(|_| "input")?;
        let ms = parts[1].parse::<u16>().map_err(|_| "delay")?;
        if ms > 1000 {
            return Err("delay");
        }
        jobs.push((n, ms));
    }
    if jobs.is_empty() {
        return Err("empty");
    }
    let (send, mut recv) = mpsc::channel(2);
    let producer = tokio::spawn(async move {
        for job in jobs {
            send.send(job).await.map_err(|_| "closed")?;
        }
        Ok::<_, &'static str>(())
    });
    let mut active = tokio::task::JoinSet::new();
    let mut index = 0;
    while let Some((n, ms)) = recv.recv().await {
        if active.len() == 2 {
            let (id, result) = active
                .join_next()
                .await
                .ok_or("missing")?
                .map_err(|_| "task")?;
            println!("{id}:{result}");
        }
        let id = index;
        active.spawn(async move {
            tokio::time::sleep(Duration::from_millis(ms.into())).await;
            (id, u64::from(n) * u64::from(n))
        });
        index += 1;
    }
    producer.await.map_err(|_| "producer")??;
    while let Some(task) = active.join_next().await {
        let (id, result) = task.map_err(|_| "task")?;
        println!("{id}:{result}");
    }
    Ok(())
}
