import type { ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import type { Profile } from '../types'
import { fetchMeta } from '../lib/api'
import { useGovtJobs } from '../lib/useGovtJobs'
import { Link } from '../lib/router'
import Icon from '../components/Icon'
import { Mark } from '../components/Layout'
import { Secretariat, Towers } from '../components/Scenes'

interface SideProps {
  to: string
  title: string
  text: string
  count: ReactNode
  colours: string
  picture: ReactNode
}

function Side({ to, title, text, count, colours, picture }: SideProps) {
  return (
    <Link
      to={to}
      className={`group relative flex min-h-80 flex-1 flex-col overflow-hidden text-white outline-offset-[-6px] transition-[flex-grow] duration-300 ease-out focus-visible:outline-white md:hover:grow-[1.12] md:focus-visible:grow-[1.12] ${colours}`}
    >
      <span className="flex flex-col p-6 pb-4 sm:p-10 sm:pb-6 lg:p-14 lg:pb-6">
        <span className="flex items-center gap-4 text-4xl font-bold tracking-tight sm:text-5xl lg:text-6xl">
          {title}
          <span className="flex size-11 items-center justify-center rounded-full bg-white/15 transition group-hover:translate-x-1 group-hover:bg-white/25">
            <Icon name="right" className="size-6" />
          </span>
        </span>
        <span className="mt-3 max-w-sm leading-snug text-white/90 sm:text-lg">{text}</span>
        <span className="mt-3 min-h-7 text-lg font-semibold">{count}</span>
      </span>
      <span className="relative min-h-36 flex-1">{picture}</span>
    </Link>
  )
}

/** The first screen: private or government jobs. */
export default function Start({ profile }: { profile: Profile | null }) {
  const meta = useQuery({ queryKey: ['meta'], queryFn: fetchMeta })
  const govt = useGovtJobs(profile)
  const jobs = (meta.data?.countries ?? []).reduce((n, c) => n + c.count, 0)
  const picture = 'absolute inset-x-0 bottom-0 size-full md:max-h-[min(48dvh,32vw)]'

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="flex items-center gap-3 bg-card px-6 py-4 sm:px-10 lg:px-14">
        <Mark className="size-9" />
        <h1 className="text-lg font-bold sm:text-2xl">Which jobs do you want to see?</h1>
      </header>
      <main className="flex flex-1 flex-col md:flex-row">
        <Side
          to="/private"
          title="Private"
          text="Software jobs from company career pages and job boards, picked for your skills."
          count={jobs ? `${jobs} jobs this week` : ''}
          colours="bg-private"
          picture={<Towers className={picture} />}
        />
        <Side
          to="/govt"
          title="Govt"
          text="Government jobs you are eligible for by age, education, marks and category."
          count={!profile ? 'Add your details once to see yours' : govt.data ? `${govt.eligible.length} open jobs you can apply for` : ''}
          colours="bg-govt"
          picture={<Secretariat className={picture} />}
        />
      </main>
    </div>
  )
}
