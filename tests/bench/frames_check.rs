mod frames;
use frames::Frames;
#[test]
fn chunked() {
    let data = "雪\r\n\nab\rc\nok\n".as_bytes();
    for k in 0..=data.len() {
        let mut f = Frames::new(3);
        let mut out = f.push(&data[..k]);
        out.extend(f.push(&data[k..]));
        assert_eq!(out, vec![Ok("雪".into()), Ok("".into()), Err(()), Ok("ok".into())]);
    }
}
#[test]
fn invalid() {
    let mut f = Frames::new(2);
    assert!(f.push(&[0xc0]).is_empty());
    assert_eq!(f.push(b"\n\r\r\n"), vec![Err(()), Ok("\r".into())]);
}
#[test]
fn zero() {
    let mut f = Frames::new(0);
    assert_eq!(f.push(b"\r\n\n1\n"), vec![Ok("".into()), Ok("".into()), Err(())]);
}
#[test]
fn max() {
    let mut f = Frames::new(usize::MAX);
    assert_eq!(f.push(b"a\n"), vec![Ok("a".into())]);
}
#[test]
fn recovery() {
    let mut f = Frames::new(2);
    for _ in 0..256 {assert!(f.push(&[1; 4096]).is_empty());}
    assert_eq!(f.push(b"!\nok\n"), vec![Err(()), Ok("ok".into())]);
}
