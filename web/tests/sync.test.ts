import assert from 'node:assert/strict'
import { test } from 'node:test'
import { cleanProfile } from '../src/lib/profile.ts'
import { cleanState, mergeState, type SyncState } from '../src/lib/sync.ts'
import { GOVT, type Application, type Profile } from '../src/types.ts'

const NOW = Date.parse('2026-12-26T12:00:00Z')
const details = { name: 'Test', born: '2000-06-10', state: 'Rajasthan', degreeKind: 'btech', degreeSubjects: ['computer'], degreeMarks: 68, class10: 81, class12: 62, updatedAt: '2026-12-01T10:00:00Z' }
const profile = (more = {}) => cleanProfile({ ...details, ...more }) as Profile
const app = (id: string, status: Application['status'], updatedAt: string): Application =>
  ({ id, status, appliedOn: '2026-12-01', notes: '', updatedAt, job: { company: 'C', title: 'T', location: 'L', url: 'https://x.example', country: GOVT } })
const state = (apps: Application[], more: Partial<SyncState> = {}): SyncState => ({ apps: Object.fromEntries(apps.map((a) => [a.id, a])), deleted: {}, ...more })

test('the newest change of each job wins, whichever copy it is in', () => {
  const a = state([app('1', 'Applied', '2026-12-02T10:00:00Z'), app('2', 'Offer', '2026-12-09T10:00:00Z')])
  const b = state([app('1', 'Interview', '2026-12-05T10:00:00Z'), app('2', 'Applied', '2026-12-03T10:00:00Z')])
  for (const merged of [mergeState(a, b, NOW), mergeState(b, a, NOW)]) assert.deepEqual([merged.apps['1'].status, merged.apps['2'].status], ['Interview', 'Offer'])
})

test('a removal reaches the other device, and a later change brings the job back', () => {
  const a = state([app('1', 'Applied', '2026-12-02T10:00:00Z')])
  assert.deepEqual(mergeState(a, state([], { deleted: { 1: '2026-12-03T10:00:00Z' } }), NOW).apps, {})
  assert.equal(mergeState(a, state([], { deleted: { 1: '2026-12-01T10:00:00Z' } }), NOW).apps['1'].status, 'Applied')
})

test('the newest details win, and are not lost when one copy has none', () => {
  const older = state([], { profile: profile() })
  const newer = state([], { profile: profile({ heightCm: 170, updatedAt: '2026-12-20T10:00:00Z' }) })
  assert.equal(mergeState(older, newer, NOW).profile?.heightCm, 170)
  assert.equal(mergeState(newer, older, NOW).profile?.heightCm, 170)
  assert.equal(mergeState(newer, state([]), NOW).profile?.heightCm, 170)
  assert.equal(mergeState(state([]), state([]), NOW).profile, undefined)
})

test('only well-formed entries are kept', () => {
  assert.equal(cleanState(null), null)
  assert.equal(cleanState({ apps: 'x' }), null)
  const clean = cleanState({ apps: { ok: app('ok', 'Applied', '2026-12-02T10:00:00Z'), bad: { status: 'Hacked' }, 'has space': app('x', 'Applied', '') }, deleted: { a: 'soon' }, profile: { born: 'x' } })
  assert.deepEqual([Object.keys(clean!.apps), clean!.deleted, clean!.profile], [['ok'], {}, undefined])
})

test('details are checked before they are used', () => {
  assert.equal(cleanProfile({ ...details, born: '2001-02-31' }), null)
  assert.equal(cleanProfile({ ...details, born: '2999-01-01' }), null)
  assert.equal(cleanProfile({ ...details, state: 'Atlantis' }), null)
  assert.equal(cleanProfile('text'), null)
  const p = profile({ class10: '81.4', class12: 400, heightCm: 20, workingSince: '2026-13', has: ['ccc', 5, '<b>'], extra: 1 })
  assert.deepEqual([p.class10, p.class12, p.heightCm, p.workingSince, p.has, p.gender, 'extra' in p], [81.4, 0, null, '', ['ccc'], 'male', false])
})
