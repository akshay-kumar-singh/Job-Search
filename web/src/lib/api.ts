import type { GovtData, Job, Meta } from '../types'

// The collector publishes JSON to the `data` branch; the app reads it straight from GitHub.
// Set VITE_DATA_URL to read from somewhere else (for example a local folder during development).
const DEFAULT_DATA_URL = 'https://raw.githubusercontent.com/akshay-kumar-singh/Job-Search/data'
export const DATA_URL = (import.meta.env.VITE_DATA_URL || DEFAULT_DATA_URL).replace(/\/$/, '')

async function getJSON<T>(path: string, cache: RequestCache = 'no-store'): Promise<T> {
  const res = await fetch(`${DATA_URL}/${path}`, { cache })
  if (!res.ok) throw new Error(res.status === 404 ? 'No data yet' : `Could not load ${path} (HTTP ${res.status})`)
  return (await res.json()) as T
}

export const fetchMeta = () => getJSON<Meta>('meta.json')

export async function fetchJobs(key: string, version: string): Promise<Job[]> {
  const data = await getJSON<{ jobs: Job[] }>(`jobs/${key}.json?v=${encodeURIComponent(version)}`)
  return data.jobs
}

/** Government openings with what each one asks for. The file is big, so an unchanged copy is not downloaded again ("no-cache" asks first). */
export async function fetchGovt(): Promise<GovtData> {
  const online = getJSON<GovtData>('govt.json', 'no-cache')
  if (!import.meta.env.DEV) return online
  // While developing: the file made by "python3 collector/govt.py" on this computer, when it is the newer one.
  const [here, there] = await Promise.allSettled([fetchLocal<GovtData>('govt.json'), online])
  const copies = [here, there].flatMap((r) => (r.status === 'fulfilled' && r.value ? [r.value] : []))
  if (!copies.length) throw new Error('No data yet')
  return copies.sort((a, b) => b.updated.localeCompare(a.updated))[0]
}

/** A private or freshly made file next to the code, served only by the development server (see vite.config.ts); null if there is none. */
export async function fetchLocal<T>(name: string): Promise<T | null> {
  const res = await fetch(`/local/${name}`, { cache: 'no-store', headers: { Accept: 'application/json' } })
  return res.ok ? ((await res.json()) as T) : null
}
