import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import type { Profile } from '../types'
import { fetchGovt } from './api'
import { matchJob, todayInIndia, type JobMatch } from './eligibility'

/** The government jobs, each checked against the person's details. */
export function useGovtJobs(profile: Profile | null) {
  const { data, isPending, error } = useQuery({ queryKey: ['govt'], queryFn: fetchGovt, refetchInterval: 30 * 60_000 })
  const today = todayInIndia()
  const lists = useMemo(() => {
    const all: JobMatch[] = data && profile ? data.jobs.map((job) => matchJob(job, profile, today)) : []
    return {
      eligible: all.filter((m) => m.verdict === 'yes'),
      toCheck: all.filter((m) => m.verdict === 'ask'),
      others: all.filter((m) => m.verdict === 'no' && (!m.job.closes || m.job.closes >= today)),
    }
  }, [data, profile, today])
  return { data, loading: isPending, error, today, ...lists }
}
export type GovtJobs = ReturnType<typeof useGovtJobs>
