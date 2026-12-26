import { useState } from 'react'
import { useGovtJobs } from '../../lib/useGovtJobs'
import type { Saved } from '../../lib/storage'
import Layout, { type NavItem } from '../../components/Layout'
import Applications, { ofArea } from '../Applications'
import Details from './Details'
import GovtHelp from './GovtHelp'
import GovtList from './GovtList'

/** Government jobs: only those that fit the person's own details. */
export default function Govt({ page, saved }: { page: string; saved: Saved }) {
  const { profile, saveProfile } = saved
  const govt = useGovtJobs(profile)
  const ready = Boolean(profile && govt.data)
  const [search, setSearch] = useState('')
  const applied = ofArea(saved.apps, 'govt').filter((a) => a.status !== 'Not interested').length
  const nav: NavItem[] = [
    { to: '/govt', label: 'Eligible', short: 'Eligible', icon: 'capitol', count: ready ? govt.eligible.length : undefined },
    { to: '/govt/check', label: 'Check yourself', short: 'Check', icon: 'question', count: ready ? govt.toCheck.length : undefined },
    { to: '/govt/applications', label: 'Applications', short: 'Applications', icon: 'clipboard', count: applied },
    { to: '/govt/details', label: 'My details', short: 'My details', icon: 'person' },
    { to: '/govt/help', label: 'How it works', short: 'Help', icon: 'info' },
  ]
  return (
    <Layout area="govt" nav={nav}>
      {page === 'applications' ? (
        <Applications area="govt" saved={saved} />
      ) : page === 'help' ? (
        <GovtHelp govt={govt} />
      ) : page === 'details' || !profile ? (
        <Details key={profile?.updatedAt} profile={profile} onSave={saveProfile} />
      ) : (
        <GovtList key={page} view={page === 'check' ? 'check' : 'eligible'} govt={govt} profile={profile} saved={saved} search={search} onSearch={setSearch} />
      )}
    </Layout>
  )
}
