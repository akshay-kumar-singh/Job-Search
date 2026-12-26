import type { GovtJob } from '../types'

/** Whole days from today to a day: 0 = today. */
export const daysTo = (day: string, today: string) => Math.round((Date.parse(day) - Date.parse(today)) / 86_400_000)

export function timeLeft(day: string, today: string): string {
  const days = daysTo(day, today)
  return days <= 0 ? 'Last day today' : days === 1 ? '1 day left' : `${days} days left`
}

/** Put on the site by its source today or yesterday. */
export const isFresh = (job: GovtJob, today: string) => Boolean(job.listed) && daysTo(today, job.listed) <= 1

/** Where the job is, without repeating the employer: "College of Art, Tilak Marg, New Delhi" is just "Tilak Marg, New Delhi" next to its name. */
export function placeOf(job: Pick<GovtJob, 'org' | 'location' | 'place'>): string {
  const place = job.location || (job.place === '?' ? '' : job.place)
  const org = job.org.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  let rest = place.replace(new RegExp(`(?:^|, )${org}(?=$|[,…-]| [(-])`, 'i'), '')
  if (rest !== place) rest = rest.replace(/^[\s,-]+|[\s,…-]+$/g, '').replace(/^\((.*)\)$/, '$1')
  return job.org.toLowerCase().includes(rest.toLowerCase()) ? '' : rest
}

export interface JobLink {
  label: string
  url: string
}
const samePage = (a: string, b: string) => a.replace(/\/+$/, '') === b.replace(/\/+$/, '')

/** Where to read about a job and where to apply. Listings often give the employer's front page as the "apply" or
 *  "notification" link, so each link is named after what it really opens. */
export function jobLinks(job: GovtJob): { read: JobLink; apply: JobLink | null; form: boolean } {
  const { apply, notification, website } = job.links
  const notice = notification && !samePage(notification, website) ? notification : ''
  const form = apply && !samePage(apply, website) && !samePage(apply, notice) ? apply : ''
  const site = website || (apply !== notice ? apply : '')
  return {
    read: notice ? { label: 'Notification', url: notice } : { label: `Listing on ${job.source.name}`, url: job.source.url },
    apply: form
      ? { label: /\.(?:pdf|docx?)(?:$|\?)/i.test(form) ? 'Application form' : job.mode === 'Online' ? 'Apply online' : 'How to apply', url: form }
      : site
        ? { label: 'Official site', url: site }
        : null,
    form: Boolean(form),
  }
}

export const TYPE_NAMES: Record<GovtJob['type'], string> = { Regular: 'Regular', Contract: 'Contract or project', Apprentice: 'Apprentice' }
export const LEVEL_NAMES = { graduate: 'Graduate', '12th': '12th pass', '10th': '10th pass or below' } as const
