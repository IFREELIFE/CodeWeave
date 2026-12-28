mod ui;
use ui::Ui;

#[test]
fn progress() {
    let mut u = Ui::default();
    assert_eq!((u.pct, u.active, u.result.as_ref()), (0, None, None));
    let n = u.start().unwrap();
    assert!(u.start().is_none());
    u.tick(n, 43);
    u.tick(n, 2);
    assert_eq!(u.pct, 43);
    u.tick(n, 255);
    assert_eq!(u.pct, 99);
}
#[test]
fn cancel() {
    let mut u = Ui::default();
    let a = u.start().unwrap();
    u.tick(a, 80);
    u.cancel();
    assert_eq!((u.pct, u.active), (0, None));
    let b = u.start().unwrap();
    assert!(b > a);
    u.tick(a, 60);
    u.finish(a, "old".into());
    assert_eq!((u.pct, u.active, u.result), (0, Some(b), None));
}
#[test]
fn finish() {
    let mut u = Ui::default();
    let n = u.start().unwrap();
    u.finish(n, "good".into());
    u.finish(n, "late".into());
    u.tick(n, 5);
    u.cancel();
    assert_eq!((u.pct, u.active, u.result.as_deref()), (100, None, Some("good")));
    assert!(u.start().unwrap() > n);
    assert_eq!((u.pct, u.result), (0, None));
}
