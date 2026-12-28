#!/bin/sh
# Disposable Redis 7.4 instance using a private UNIX socket. No host endpoint.
set -eu
dir="$(mktemp -d /tmp/cw-redis-XXXXXXXX)"
sock="$dir/redis.sock"
pid=''
r() { redis-cli -e -s "$sock" --raw "$@"; }
stop() {
    if [ -n "$pid" ]; then
        r SHUTDOWN NOSAVE >/dev/null 2>&1 || kill "$pid" 2>/dev/null || :
        wait "$pid" || :
        pid=''
    fi
}
trap stop EXIT
trap 'exit 1' TERM INT
start() {
    redis-server --dir "$dir" --port 0 --unixsocket "$sock" --unixsocketperm 700 \
        --save '' --appendonly yes --appendfsync always >"$dir/log" 2>&1 &
    pid=$!
    count=0
    until [ "$(r PING 2>/dev/null || :)" = PONG ]; do
        kill -0 "$pid"
        count=$((count+1))
        [ "$count" -lt 15 ]
        sleep 1
    done
}
start

# The fence must outlive the value. Versions are small positive integers in this drill.
write='local n = tonumber(ARGV[1])
local current = tonumber(redis.call("GET", KEYS[1]) or "0")
if n <= current then return 0 end
redis.call("SET", KEYS[1], ARGV[1])
redis.call("SET", KEYS[2], ARGV[2], "EX", 60)
return 1'
put() { r EVAL "$write" 2 'fence:{one}' 'cache:{one}' "$1" "$2"; }
[ "$(put 2 new)" = 1 ]
[ "$(put 1 stale)" = 0 ]
[ "$(r GET 'cache:{one}')" = new ]
[ "$(r DEL 'cache:{one}')" = 1 ]
[ "$(put 1 stale)" = 0 ]
[ "$(r EXISTS 'cache:{one}')" = 0 ]

# Crash window is simulated by disconnecting the original reader before XACK.
[ "$(r XGROUP CREATE events accounting 0 MKSTREAM)" = OK ]
id="$(r XADD events '*' units 3)"
first="$(r XREADGROUP GROUP accounting worker1 COUNT 1 STREAMS events '>')"
printf '%s\n' "$first" | grep -Fxq "$id"
[ "$(r XPENDING events accounting | head -n 1)" = 1 ]
apply='if redis.call("SADD", KEYS[1], ARGV[1]) == 0 then return 0 end
redis.call("INCRBY", KEYS[2], 3)
return 1'
[ "$(r EVAL "$apply" 2 'seen:{one}' 'used:{one}' "$id")" = 1 ]
stop
start
# min-idle=0 only in a single-reader drill with the first reader already gone.
claimed="$(r XAUTOCLAIM events accounting worker2 0 0-0 COUNT 1 JUSTID)"
printf '%s\n' "$claimed" | grep -Fxq "$id"
[ "$(r EVAL "$apply" 2 'seen:{one}' 'used:{one}' "$id")" = 0 ]
[ "$(r GET 'used:{one}')" = 3 ]
[ "$(r XACK events accounting "$id")" = 1 ]
[ "$(r XPENDING events accounting | head -n 1)" = 0 ]
[ "$(put 1 stale)" = 0 ]
[ "$(put 3 latest)" = 1 ]
[ "$(r GET 'cache:{one}')" = latest ]
stop
echo 'PASS redis fence=3 replay_effects=0 pending=0'
