import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchMeta } from '../../lib/api'
import { navigate } from '../../lib/router'
import { usePref, type Saved } from '../../lib/storage'
import Layout, { type NavItem } from '../../components/Layout'
import ListSkeleton from '../../components/ListSkeleton'
import Applications, { ofArea } from '../Applications'
import Companies from './Companies'
import Jobs, { NO_FILTERS, type JobFilters } from './Jobs'
import PrivateHelp from './PrivateHelp'

/** Private jobs: tech roles that match the skills on the résumé. */
export default function Private({ page, saved }: { page: string; saved: Saved }) {
  const { data: meta, isPending } = useQuery({ queryKey: ['meta'], queryFn: fetchMeta, refetchInterval: 15 * 60_000 })
  const [stored, setFilters] = usePref<Partial<JobFilters>>('job-filters', NO_FILTERS)
  const filters = { ...NO_FILTERS, ...stored }
  const [company, setCompany] = useState<string | null>(null)
  const applied = ofArea(saved.apps, 'private').filter((a) => a.status !== 'Not interested').length
  const nav: NavItem[] = [
    { to: '/private', label: 'Jobs', short: 'Jobs', icon: 'briefcase', count: meta?.countries.reduce((n, c) => n + c.count, 0) },
    { to: '/private/companies', label: 'Fintech companies', short: 'Companies', icon: 'building' },
    { to: '/private/applications', label: 'Applications', short: 'Applications', icon: 'clipboard', count: applied },
    { to: '/private/help', label: 'How it works', short: 'Help', icon: 'info' },
  ]

  return (
    <Layout area="private" nav={nav}>
      {page === 'applications' ? (
        <Applications area="private" saved={saved} countries={meta?.countries} />
      ) : isPending ? (
        <ListSkeleton />
      ) : !meta ? (
        <div className="card p-6 text-muted">
          <p className="text-lg font-semibold text-ink">No job data yet</p>
          <p className="mt-1">It is collected every 6 hours. To collect it now, open the repository on GitHub, then Actions, Collect jobs, Run workflow.</p>
        </div>
      ) : page === 'companies' ? (
        <Companies
          meta={meta}
          onShowJobs={(name, stretch) => {
            setFilters({ ...NO_FILTERS, stretch })
            setCompany(name)
            navigate('/private')
          }}
        />
      ) : page === 'help' ? (
        <PrivateHelp meta={meta} />
      ) : (
        <Jobs meta={meta} saved={saved} filters={filters} onFilters={setFilters} company={company} onClearCompany={() => setCompany(null)} />
      )}
      {page !== 'applications' && meta && <Credits />}
    </Layout>
  )
}

function Credits() {
  const boards = [
    ['MyCareersFuture', 'https://www.mycareersfuture.gov.sg'],
    ['Arbeitnow', 'https://www.arbeitnow.com'],
    ['Cutshort', 'https://cutshort.io'],
    ['Himalayas', 'https://himalayas.app'],
    ['Remotive', 'https://remotive.com'],
  ]
  return (
    <p className="mt-12 text-sm text-faint">
      Jobs come from company careers pages,{' '}
      {boards.map(([name, url]) => (
        <span key={name}>
          <a href={url} target="_blank" rel="noopener" className="underline hover:text-ink">
            {name}
          </a>
          ,{' '}
        </span>
      ))}
      <a href="https://remoteok.com" target="_blank" rel="noopener" className="underline hover:text-ink">
        Remote OK
      </a>{' '}
      and Workable's job search. You always apply on the employer's or the board's own page.
    </p>
  )
}
