use axum::{extract::State, http::StatusCode, routing::post, Json, Router};
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use tokio_postgres::{Client, NoTls};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Reservation {
    request_id: String,
    units: i32,
}

impl Reservation {
    fn valid(&self) -> bool {
        (1..=64).contains(&self.request_id.len())
            && self
                .request_id
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b == b'-')
            && (1..=500).contains(&self.units)
    }
}

async fn reserve(
    State(db): State<Arc<Client>>,
    Json(item): Json<Reservation>,
) -> Result<Json<Reservation>, StatusCode> {
    if !item.valid() {
        return Err(StatusCode::BAD_REQUEST);
    }
    // Same id and same payload is a replay. A changed quantity is a conflict.
    let row = db
        .query_opt(
            "INSERT INTO reservations(request_id, units) VALUES($1, $2)
         ON CONFLICT (request_id) DO UPDATE SET units = excluded.units
         WHERE reservations.units = excluded.units RETURNING units",
            &[&item.request_id, &item.units],
        )
        .await
        .map_err(|_| StatusCode::SERVICE_UNAVAILABLE)?;
    row.map(|_| Json(item)).ok_or(StatusCode::CONFLICT)
}

fn app(db: Arc<Client>) -> Router {
    Router::new()
        .route("/reservations", post(reserve))
        .with_state(db)
}

async fn connect(config: &str) -> Result<Client, tokio_postgres::Error> {
    let (db, session) = tokio_postgres::connect(config, NoTls).await?;
    tokio::spawn(async move {
        if session.await.is_err() {
            eprintln!("Database connection closed");
        }
    });
    Ok(db)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = connect(&std::env::var("LOCAL_POSTGRES")?).await?;
    db.batch_execute(include_str!("../schema.sql")).await?;
    let socket = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(socket, app(Arc::new(db))).await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{body::Body, http::Request};
    use tower::ServiceExt;

    #[test]
    fn boundaries() {
        for (key, units, ok) in [
            ("", 1, false),
            ("a", 0, false),
            ("b-7", 500, true),
            ("a", 501, false),
            ("x y", 1, false),
        ] {
            assert_eq!(
                Reservation {
                    request_id: key.into(),
                    units
                }
                .valid(),
                ok
            );
        }
    }

    #[tokio::test]
    #[ignore = "requires TEST_POSTGRES on an isolated instance"]
    async fn replay() {
        let db = Arc::new(
            connect(&std::env::var("TEST_POSTGRES").unwrap())
                .await
                .unwrap(),
        );
        let sql = include_str!("../schema.sql").replace("CREATE TABLE", "CREATE TEMP TABLE");
        db.batch_execute(&sql).await.unwrap();
        let router = app(db.clone());
        let call = |units: i32| {
            router.clone().oneshot(
                Request::post("/reservations")
                    .header("content-type", "application/json")
                    .body(Body::from(format!(
                        r#"{{"request_id":"order-1","units":{units}}}"#
                    )))
                    .unwrap(),
            )
        };
        let (a, b) = tokio::join!(call(4), call(4));
        assert_eq!(a.unwrap().status(), StatusCode::OK);
        assert_eq!(b.unwrap().status(), StatusCode::OK);
        assert_eq!(call(3).await.unwrap().status(), StatusCode::CONFLICT);
        assert_eq!(call(0).await.unwrap().status(), StatusCode::BAD_REQUEST);
        let row = db
            .query_one("SELECT units FROM reservations", &[])
            .await
            .unwrap();
        assert_eq!(row.get::<_, i32>(0), 4);
    }
}
