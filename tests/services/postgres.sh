#!/bin/sh
# Fresh PostgreSQL 16, no TCP or credentials inherited from the host.
set -eu
dir="$(mktemp -d /tmp/cw-pg-XXXXXXXX)"
export PGHOST="$dir" PGDATA="$dir/data" PGDATABASE=postgres PGUSER=postgres
export PGCONNECT_TIMEOUT=3 PGOPTIONS='-c statement_timeout=12000'
unset PGSERVICE PGSERVICEFILE PGPASSWORD PGHOSTADDR
sql() { psql -XqAt -v ON_ERROR_STOP=1 "$@"; }
stop() { pg_ctl -D "$PGDATA" -m fast -w -t 12 stop >/dev/null 2>&1 || :; }
initdb -D "$PGDATA" -U postgres -A trust --no-locale -E UTF8 >"$dir/init.log"
trap stop EXIT
trap 'exit 1' TERM INT
pg_ctl -D "$PGDATA" -o "-c listen_addresses='' -c unix_socket_directories=$dir -c shared_buffers=16MB" \
    -l "$dir/postgres.log" -w -t 20 start >/dev/null
[ "$(sql -c 'SHOW data_directory')" = "$PGDATA" ]
[ "$(sql -c 'SHOW listen_addresses')" = "" ]
sql <<'SQL'
CREATE TABLE queue(id int PRIMARY KEY, epoch int NOT NULL DEFAULT 0);
INSERT INTO queue (id) VALUES (1),(2);
CREATE TABLE inbox(event text PRIMARY KEY, units int NOT NULL);
CREATE TABLE ledger(id int PRIMARY KEY, used int NOT NULL CHECK(used>=0));
INSERT INTO ledger VALUES(1,0);
SQL

# Hold row one, then prove a second transaction can only see row two.
PGAPPNAME=hold_queue sql >"$dir/holder.log" <<'SQL' &
BEGIN;
SELECT id FROM queue WHERE id=1 FOR UPDATE;
SELECT pg_sleep(6);
ROLLBACK;
SQL
holder=$!
n=0
until [ "$(sql -c "SELECT count(*) FROM pg_stat_activity WHERE application_name='hold_queue' AND wait_event='PgSleep'")" = 1 ]; do
    n=$((n+1))
    [ "$n" -lt 12 ]
    sleep 0.2
done
[ "$(sql -c 'SELECT id FROM queue ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED')" = 2 ]
wait "$holder"
[ "$(sql -c 'SELECT id FROM queue ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED')" = 1 ]
apply='WITH accepted AS (
  INSERT INTO inbox(event,units) VALUES ('"'"'x'"'"',3)
  ON CONFLICT(event) DO NOTHING RETURNING units
) UPDATE ledger SET used=used+a.units FROM accepted a WHERE ledger.id=1 RETURNING used;'
[ "$(sql -c "$apply")" = 3 ]
[ -z "$(sql -c "$apply")" ]
sql -c 'BEGIN; UPDATE ledger SET used=99 WHERE id=1; ROLLBACK;'
[ "$(sql -c 'SELECT used,(SELECT count(*) FROM inbox) FROM ledger')" = '3|1' ]
pg_ctl -D "$PGDATA" -m fast -w -t 12 stop >/dev/null
trap - EXIT
echo 'PASS postgres skip_locked=2 replay_effects=0 receipts=1'
