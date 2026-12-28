type Update = { enabled?: boolean; limit?: number | null }
type Profile = { enabled: boolean; limit: number | null }

function update(current: Profile, delta: Update): Profile {
  return {
    enabled: delta.enabled ?? current.enabled,
    limit: delta.limit === undefined ? current.limit : delta.limit,
  }
}

function parse(value: unknown): Update {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new TypeError()
  const result: Update = {}
  if ('enabled' in value) {
    if (typeof value.enabled !== 'boolean') throw new TypeError()
    result.enabled = value.enabled
  }
  if ('limit' in value) {
    const n = value.limit
    if (n !== null && (typeof n !== 'number' || !Number.isSafeInteger(n) || n < 0)) throw new TypeError()
    result.limit = n
  }
  return result
}

function verify(ok: boolean, id: string) {
  if (!ok) throw new Error('violation/' + id)
  console.log('ok/' + id)
}

// @ts-expect-error callers must omit undisclosed fields rather than send undefined.
const invalid: Update = { limit: undefined }
const original: Profile = { enabled: true, limit: 5 }
const next = (raw: unknown) => update(original, parse(raw))
const rejected = (value: unknown) => {
  try { parse(value); return false } catch (e) { return e instanceof TypeError }
}
verify(next({}).limit === 5 && [invalid, { limit: '0' }, { enabled: null }].every(rejected), 'omit')
verify(next({ enabled: false, limit: 0 }).enabled === false && next({ limit: 0 }).limit === 0, 'falsy')
verify(next({ limit: null }).limit === null && original.limit === 5, 'clear')
