import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ageOn, matchJob, todayInIndia, yearsWorked } from '../src/lib/eligibility.ts'
import type { AgeLimit, Condition, GovtJob, GovtPost, Profile } from '../src/types.ts'

// A made-up person: 26 years old on the day the tests take as today, B.Tech Computer Science, four months in the first job.
const TODAY = '2026-12-26'
const me: Profile = {
  name: 'Test', born: '2000-06-10', gender: 'male', ews: false, state: 'Rajasthan', class10: 81, class12: 62, class12Subjects: ['science', 'physics', 'chemistry', 'maths'],
  degree: 'B.Tech', degreeKind: 'btech', degreeSubjects: ['computer'], degreeMarks: 68, degreeCgpa: 7.3, workingSince: '2026-08', heightCm: null, languages: [], has: [], updatedAt: '',
}
const degree = (subjects: string[], kind = '', more = {}): Condition => ({ need: 'degree', kind, in: subjects, ...more })
const any = degree(['any'])
const post = (needs: Condition[][][], more: Partial<GovtPost> = {}): GovtPost => ({ name: 'Assistant', total: 10, general: 5, ews: 1, age: { min: [18], max: [35], on: '2026-12-01' }, needs, education: '', ...more })
const job = (posts: GovtPost[], more: Partial<GovtJob> = {}): GovtJob => ({
  id: 'x', title: 'Assistant', org: 'Office', place: '', sector: 'Other', type: 'Regular', opens: '2026-12-01', closes: '2027-01-10', exam: '', fee: '', salary: '', location: '', mode: 'Online',
  total: 10, caution: '', links: { apply: '', notification: '', website: '' }, source: { name: 'A', url: 'https://a.example' }, listed: '', found: '', posts, ...more,
})
const verdict = (needs: Condition[][][], more: Partial<GovtPost> = {}, about: Partial<GovtJob> = {}, person: Partial<Profile> = {}) =>
  matchJob(job([post(needs, more)], about), { ...me, ...person }, TODAY).verdict
const age = (limit: AgeLimit, about: Partial<GovtJob> = {}) => verdict([[[any]]], { age: limit }, about)

test('age is counted to the day', () => {
  assert.equal(ageOn('2000-06-10', '2026-06-09'), 25)
  assert.equal(ageOn('2000-06-10', '2026-06-10'), 26)
  assert.equal(age({ max: [26], on: '2026-06-09' }), 'yes')
  assert.equal(age({ max: [26], on: '2026-06-10' }), 'no') // 26 years are over on the birthday itself
  assert.equal(age({ min: [27], max: [35], on: '2026-12-01' }), 'no')
  assert.equal(age({ born_from: '2000-06-10', born_to: '2008-06-10' }), 'yes')
  assert.equal(age({ born_from: '2000-06-11' }), 'no')
})

test('an age limit that is not clear is left to the person', () => {
  assert.equal(age({}), 'ask')
  assert.equal(age({ none: true }), 'yes')
  assert.equal(age({ max: [25, 30], on: '2026-12-01' }), 'ask') // the listing does not say which limit is this post's
  assert.equal(age({ max: [27, 30], on: '2026-12-01' }), 'yes')
  assert.equal(age({ max: [27] }, { closes: '2027-05-01' }), 'ask') // no date given, and the 27th birthday is near
  assert.equal(age({ max: [27] }, { closes: '2027-01-10' }), 'yes')
})

test('degree, branch and marks', () => {
  assert.equal(verdict([[[any]]]), 'yes')
  assert.equal(verdict([[[degree(['computer', 'electronics'], 'btech')]]]), 'yes')
  assert.equal(verdict([[[degree(['engineering'], 'btech')]]]), 'yes')
  assert.equal(verdict([[[degree(['civil'], 'btech')]]]), 'no')
  assert.equal(verdict([[[degree(['computer'], 'bca')]]]), 'ask')
  assert.equal(verdict([[[degree(['any'], '', { percent: 68 })]]]), 'yes')
  assert.equal(verdict([[[degree(['any'], '', { percent: 70 })]]]), 'no')
  assert.equal(verdict([[[degree(['any'], '', { cgpa: 7.5 })]]]), 'no')
  assert.equal(verdict([[[{ need: 'higher', name: "Master's degree" }]]]), 'no')
  assert.equal(verdict([[[{ need: 'course', name: 'an ITI certificate' }]]]), 'no')
  assert.equal(verdict([[[{ need: 'class12', with: ['physics', 'maths'], percent: 60 }]]]), 'yes')
  assert.equal(verdict([[[{ need: 'class12', percent: 65 }]]]), 'no')
  assert.equal(verdict([[[{ need: 'class12', with: ['biology'] }]]]), 'no')
  assert.equal(verdict([[[{ need: 'not-graduate' }]]]), 'no')
})

test('one of several ways into a post is enough, but every part of it counts', () => {
  const master: Condition = { need: 'higher', name: "Master's degree" }
  assert.equal(verdict([[[master], [degree(['computer'], 'btech')]]]), 'yes')
  assert.equal(verdict([[[any, { need: 'cert', name: 'gate' }]]]), 'no')
  assert.equal(verdict([[[any]], [[master]]]), 'no')
})

test('seats for the general category', () => {
  assert.equal(verdict([[[any]]], { general: 0, ews: 3 }), 'no')
  assert.equal(verdict([[[any]]], { general: 0, ews: 3 }, {}, { ews: true }), 'yes')
  assert.equal(verdict([[[any]]], { general: 0, ews: 0 }, {}, { ews: true }), 'no')
  assert.equal(verdict([[[any]]], { general: null }), 'yes')
  assert.equal(verdict([[[any], [{ need: 'reserved' }]], [[{ need: 'reserved' }]]]), 'no')
})

test('state posts', () => {
  assert.equal(verdict([[[any]]], {}, { place: 'Rajasthan' }), 'yes')
  assert.equal(verdict([[[any]]], {}, { place: 'Uttar Pradesh' }), 'ask')
  assert.equal(verdict([[[any]]], {}, { place: 'Tamil Nadu' }), 'no') // needs Tamil
  assert.equal(verdict([[[any]]], {}, { place: 'Tamil Nadu' }, { languages: ['tamil'] }), 'ask')
  assert.equal(verdict([[[any]]], {}, { place: 'Nagaland' }), 'no')
  assert.equal(verdict([[[any]]], {}, { place: '?' }), 'ask')
  const local: Condition = { need: 'residents', text: 'Must be a resident of Rajasthan' }
  assert.equal(verdict([[[any]], [[local]]], {}, { place: 'Rajasthan' }), 'yes')
  assert.equal(verdict([[[any]], [[local]]], {}, { place: 'Rajasthan' }, { state: 'Bihar' }), 'no')
  assert.equal(verdict([[[any]], [[{ need: 'residents', text: 'Resident of the same village' }]]], {}, { place: 'Rajasthan' }), 'ask')
})

test('experience', () => {
  const years = (n: number | null): Condition[][][] => [[[any]], [[{ need: 'experience', years: n }]]]
  assert.equal(yearsWorked('2026-08', '2027-01-10'), 5 / 12)
  assert.equal(verdict(years(2)), 'no')
  assert.equal(verdict(years(null)), 'ask')
  assert.equal(verdict(years(1), {}, {}, { workingSince: '2025-01' }), 'ask') // enough, but is it the right kind of work?
})

test('apprenticeships', () => {
  assert.equal(verdict([[[any]]], {}, { type: 'Apprentice' }), 'yes')
  assert.equal(verdict([[[any]]], {}, { type: 'Apprentice' }, { workingSince: '2025-01' }), 'ask')
  assert.equal(verdict([[[any]], [[{ need: 'fresher' }]]], {}, { type: 'Apprentice' }, { workingSince: '2025-01' }), 'no')
})

test('certificates, height, gender and closed groups', () => {
  const needs = (c: Condition): Condition[][][] => [[[any]], [[c]]]
  assert.equal(verdict(needs({ need: 'cert', name: 'ccc' })), 'ask') // many have it, so it asks
  assert.equal(verdict(needs({ need: 'cert', name: 'ccc' }), {}, {}, { has: ['ccc'] }), 'yes')
  assert.equal(verdict(needs({ need: 'cert', name: 'gate' })), 'no')
  assert.equal(verdict(needs({ need: 'physical', text: 'Height 168 cm', height: 168 })), 'ask')
  assert.equal(verdict(needs({ need: 'physical', text: 'Height 168 cm', height: 168 }), {}, {}, { heightCm: 170 }), 'yes')
  assert.equal(verdict(needs({ need: 'physical', text: 'Height 168 cm', height: 168 }), {}, {}, { heightCm: 165 }), 'no')
  assert.equal(verdict(needs({ need: 'gender', name: 'female' })), 'no')
  assert.equal(verdict(needs({ need: 'group', name: 'retired staff' })), 'no')
  assert.equal(verdict(needs({ need: 'language', name: 'tamil' })), 'no')
  assert.equal(verdict(needs({ need: 'typing' })), 'yes') // said in a note
})

test('what was not understood is never a yes', () => {
  assert.equal(verdict([[[any, { need: 'unclear', text: 'something odd' }]]]), 'ask')
  assert.equal(verdict([[[{ need: 'details' }]]]), 'no')
  assert.equal(verdict([[[{ need: 'details' }]]], { name: 'Software Developer' }), 'ask')
})

test('a job closes after its last day in India', () => {
  assert.equal(todayInIndia(new Date('2026-12-25T18:29:00Z')), '2026-12-25')
  assert.equal(todayInIndia(new Date('2026-12-25T18:31:00Z')), '2026-12-26')
  assert.equal(verdict([[[any]]], {}, { closes: TODAY }), 'yes')
  assert.equal(verdict([[[any]]], {}, { closes: '2026-12-25' }), 'no')
  assert.equal(verdict([[[any]]], {}, { closes: '', opens: '2027-02-01' }), 'yes')
})

test('only the posts that fit are listed, the best first', () => {
  const m = matchJob(job([post([[[degree(['civil'], 'btech')]]], { name: 'Civil' }), post([[[any]]], { name: 'General' }), post([[[degree(['computer'], 'btech')]]], { name: 'IT' })]), me, TODAY)
  assert.deepEqual([m.verdict, m.posts.map((p) => p.post.name), m.ownSubject, m.seats], ['yes', ['IT', 'General'], true, 10])
})

test('the second site can rule a post out or raise a question', () => {
  const second = (more: Partial<GovtPost>, about = {}) => ({ other: { source: { name: 'B', url: 'https://b.example' }, closes: '2027-01-10', closed_to: '', caution: '', posts: [post([[[any]]], more)], ...about } })
  assert.equal(verdict([[[any]]], {}, second({})), 'yes')
  assert.equal(verdict([[[any]]], {}, second({ needs: [[[any]], [[{ need: 'experience', years: 3 }]]] })), 'no')
  assert.equal(verdict([[[any]]], {}, second({ age: { max: [25], on: '2026-12-01' } })), 'ask')
  assert.equal(verdict([[[any]]], {}, second({}, { closed_to: 'retired staff' })), 'no')
  assert.equal(verdict([[[any]]], { general: null }, second({ general: 0, ews: 0 })), 'no') // seat numbers only on the second site
})
