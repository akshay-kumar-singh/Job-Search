export type VisaLevel = '' | 'good' | 'warn'

/** One job, as written by the collector to jobs/<country>.json on the data branch. */
export interface Job {
  id: string
  company: string
  title: string
  location: string
  url: string
  source: string
  posted: string
  salary: string
  target: boolean
  fit: number
  years: number | null
  stretch: boolean
  why: string
  visa: string[]
  visa_level: VisaLevel
  found: string
  closed: boolean
  closed_on?: string
  fintech?: boolean
  sector?: string
}

/** A job as shown in a list: the countries it was found for (a "Stockholm / London" role is in two). */
export interface ListedJob extends Job {
  countryKeys: string[]
}

export interface CountrySummary {
  key: string
  name: string
  flag: string
  group: string
  visa: boolean
  count: number
  stretch: number
  new: number
  fintech?: number
  fintech_stretch?: number
  fintech_new?: number
  boards: [string, string][]
}

/** A fintech company in the directory: followed by the bot (its careers page is checked every run)
 *  or seen on a job board this week. */
export interface FintechCompany {
  name: string
  sector: string
  url: string
  open: number // matching roles on the Jobs list
  stretch: number // matching roles on the Stretch list
  countries: string[]
  followed: boolean
}

export interface SourceStatus {
  name: string
  type: string
  ok: boolean
  matches: number
  error: string
}

export interface Meta {
  updated: string
  schedule: string
  scanned: number
  experience_years: number | null
  max_required_years: number
  stretch_years: number
  min_score?: number
  max_posting_age_days?: number
  keep_closed_days?: number
  skills?: [string, number][]
  company_boards?: number
  discovered_boards?: number
  fintech_companies?: FintechCompany[]
  countries: CountrySummary[]
  sources: SourceStatus[]
}

export const STATUSES = ['Applied', 'Interview', 'Offer', 'Rejected', 'Not interested'] as const
export type Status = (typeof STATUSES)[number]

/** A job you acted on, with a copy of the job's details so it stays listed after the job leaves the data.
 *  Saved in the browser and online (see lib/storage.ts). */
export interface Application {
  id: string
  status: Status
  appliedOn: string
  notes: string
  updatedAt?: string // when it last changed (ISO); when two devices disagree, the newest change wins
  job: { company: string; title: string; location: string; url: string; country: string } // country: GOVT for a government job
}
export const GOVT = 'govt'

// ---------------------------------------------------------------- government jobs

/** One thing a government post asks for, as read from its listing by collector/eligibility.py. */
export type Condition =
  | { need: 'degree'; kind: string; in: string[]; percent?: number; cgpa?: number }
  | { need: 'class12' | 'class10' | 'class8'; with?: string[]; percent?: number }
  | { need: 'higher' | 'course' | 'cert' | 'language' | 'gender' | 'group'; name: string }
  | { need: 'experience'; years: number | null }
  | { need: 'physical'; text: string; height?: number }
  | { need: 'residents' | 'unclear'; text: string }
  | { need: 'typing' | 'computer' | 'not-graduate' | 'fresher' | 'postwise' | 'details' | 'reserved' }

export interface AgeLimit {
  min?: number[] // two numbers (lowest, highest) when the listing gives several and does not say which is this post's
  max?: number[]
  on?: string // the date the age is counted on
  born_from?: string
  born_to?: string
  varies?: boolean
  none?: boolean // the notification is known to give no age limit
}

export interface GovtPost {
  name: string
  total: number | null
  general: number | null // seats for the general category; null when the listing does not say
  ews: number | null
  age: AgeLimit
  /** Every clause must be met; a clause is met by any one of its alternatives; an alternative by all its conditions. */
  needs: Condition[][][]
  education: string
}

export interface GovtSource {
  name: string
  url: string
}

export interface GovtJob {
  id: string
  title: string
  org: string
  place: string // '' = all of India, a state's name, or '?' when it is not clear
  sector: string
  type: 'Regular' | 'Contract' | 'Apprentice'
  opens: string
  closes: string
  exam: string
  fee: string
  salary: string
  location: string
  mode: string
  total: number | null
  caution: string // a group some of the wording limits the job to
  links: { apply: string; notification: string; website: string }
  source: GovtSource
  other?: { source: GovtSource; closes: string; closed_to: string; caution: string; posts: GovtPost[] }
  listed: string
  found: string
  posts: GovtPost[]
}

export interface GovtData {
  updated: string
  schedule: string
  checked: number
  sources: (GovtSource & { ok: boolean; listed: number })[]
  official_sites: [string, string][]
  jobs: GovtJob[]
}

/** The person's own details. Kept in their browser (and their private online copy), never in the code or the job data. */
export interface Profile {
  name: string
  born: string // YYYY-MM-DD
  gender: 'male' | 'female'
  ews: boolean // has an EWS certificate
  state: string
  class10: number // marks in %
  class12: number
  class12Subjects: string[]
  degree: string // as written on the certificate, for display
  degreeKind: string // btech, bca, bsc, ...
  degreeSubjects: string[]
  degreeMarks: number // in %
  degreeCgpa: number | null // out of 10
  workingSince: string // YYYY-MM of the first job, '' if none
  heightCm: number | null
  languages: string[] // besides Hindi and English
  has: string[] // certificates: ccc, olevel, licence, ...
  updatedAt: string // ISO time; when two copies disagree, the newest wins
}
