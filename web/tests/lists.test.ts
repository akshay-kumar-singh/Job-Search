import assert from 'node:assert/strict'
import { test } from 'node:test'
import { daysTo, jobLinks, placeOf, timeLeft } from '../src/lib/govt.ts'
import { pageList } from '../src/lib/paging.ts'
import type { GovtJob } from '../src/types.ts'

const links = (apply: string, notification: string, website: string, mode = 'Online') => {
  const { read, apply: go, form } = jobLinks({ mode, links: { apply, notification, website }, source: { name: 'FreeJobAlert', url: 'https://fja.example' } } as GovtJob)
  return [read.label, read.url, go?.label, go?.url, form]
}

test('links are named after what they open', () => {
  const [site, notice, form] = ['https://office.example/', 'https://office.example/advt.pdf', 'https://apply.example/register']
  assert.deepEqual(links(form, notice, site), ['Notification', notice, 'Apply online', form, true])
  assert.deepEqual(links(site, notice, 'https://office.example'), ['Notification', notice, 'Official site', 'https://office.example', false])
  assert.deepEqual(links(notice, notice, site), ['Notification', notice, 'Official site', site, false])
  assert.deepEqual(links(site, site, site), ['Listing on FreeJobAlert', 'https://fja.example', 'Official site', site, false]) // one address for everything
  assert.deepEqual(links('https://office.example/form.pdf', notice, site, 'Offline'), ['Notification', notice, 'Application form', 'https://office.example/form.pdf', true])
  assert.deepEqual(links('', notice, ''), ['Notification', notice, undefined, undefined, false])
  assert.deepEqual(links('', '', ''), ['Listing on FreeJobAlert', 'https://fja.example', undefined, undefined, false])
})

test('a place does not repeat the employer', () => {
  const place = (org: string, location: string, state = '?') => placeOf({ org, location, place: state })
  assert.equal(place('College of Art', 'College of Art, 20-22, Tilak Marg, New Delhi - 110001'), '20-22, Tilak Marg, New Delhi - 110001')
  assert.equal(place('Munitions India Limited', 'Munitions India Limited-Corporate Office, Pune'), 'Corporate Office, Pune')
  assert.equal(place('State University, Agra', 'Directorate of Sports, State University, Agra'), 'Directorate of Sports')
  assert.equal(place('State University', 'Department of Commerce, State University, Agra'), 'Department of Commerce, Agra')
  assert.equal(place('State University', 'Directorate of Physical Plant, State University…'), 'Directorate of Physical Plant')
  assert.equal(place('State University', 'State University Press, Agra'), 'State University Press, Agra')
  assert.equal(place('Cancer Hospital, Muzaffarpur', 'Cancer Hospital, Muzaffarpur (Bihar)'), 'Bihar')
  assert.equal(place('High Court of Kerala', 'High Court of Kerala'), '')
  assert.equal(place('Kerala Public Service Commission', 'Kerala'), '')
  assert.equal(place('Office (Head) [A+]', 'Kheda and Anand districts, transferable…'), 'Kheda and Anand districts, transferable…')
  assert.equal(place('Some Office', '', 'Bihar'), 'Bihar')
  assert.equal(place('Some Office', ''), '')
})

test('days left', () => {
  assert.equal(daysTo('2027-01-01', '2026-12-26'), 6)
  assert.deepEqual(['2026-12-26', '2026-12-27', '2027-01-05'].map((d) => timeLeft(d, '2026-12-26')), ['Last day today', '1 day left', '10 days left'])
})

test('page numbers never take more than seven places', () => {
  for (let pages = 1; pages <= 30; pages++)
    for (let page = 1; page <= pages; page++) {
      const list = pageList(page, pages)
      assert.ok(list.length <= 7 && list.includes(page) && list[0] === 1 && list.at(-1) === pages, `${page} of ${pages}: ${list}`)
    }
})
