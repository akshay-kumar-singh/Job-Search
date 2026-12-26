import type { Profile } from '../types'

// The person's own details, as typed on "My details" or read from my-details.json. They stay in the browser and in the
// private online copy (lib/sync.ts); nothing here is ever part of the site's code or of the published job data.

export const STATES = [
  'Andaman and Nicobar', 'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chandigarh', 'Chhattisgarh',
  'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jammu and Kashmir', 'Jharkhand',
  'Karnataka', 'Kerala', 'Ladakh', 'Lakshadweep', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha',
  'Puducherry', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
]
/** Languages a state job may ask for, besides Hindi and English (which everyone using this site is assumed to know). */
export const LANGUAGES = [
  'assamese', 'bengali', 'gujarati', 'kannada', 'konkani', 'maithili', 'malayalam', 'manipuri', 'marathi', 'mizo', 'nepali', 'odia', 'punjabi',
  'sanskrit', 'tamil', 'telugu', 'urdu',
]
export const DEGREES: [string, string][] = [
  ['btech', 'B.E. / B.Tech'], ['bca', 'BCA'], ['bsc', 'B.Sc'], ['bcom', 'B.Com'], ['bba', 'BBA'], ['ba', 'BA'], ['other', 'Another degree'], ['', 'No degree'],
]
export const DEGREE_SUBJECTS: [string, string][] = [
  ['computer', 'Computer Science / IT'], ['electronics', 'Electronics'], ['electrical', 'Electrical'], ['mechanical', 'Mechanical'], ['civil', 'Civil'],
  ['chemical', 'Chemical'], ['maths', 'Maths'], ['physics', 'Physics'], ['chemistry', 'Chemistry'], ['biology', 'Biology'], ['commerce', 'Commerce'],
  ['economics', 'Economics'], ['management', 'Management'], ['arts', 'Arts'], ['general', 'Another subject'],
]
export const CLASS12_STREAMS: [string, string, string[]][] = [
  ['pcm', 'Science with Maths (PCM)', ['science', 'physics', 'chemistry', 'maths']],
  ['pcb', 'Science with Biology (PCB)', ['science', 'physics', 'chemistry', 'biology']],
  ['pcmb', 'Science with Maths and Biology', ['science', 'physics', 'chemistry', 'maths', 'biology']],
  ['commerce', 'Commerce', ['commerce']],
  ['arts', 'Arts', ['arts']],
]

export const EMPTY_PROFILE: Profile = {
  name: '', born: '', gender: 'male', ews: false, state: '', class10: 0, class12: 0, class12Subjects: ['science', 'physics', 'chemistry', 'maths'],
  degree: '', degreeKind: 'btech', degreeSubjects: ['computer'], degreeMarks: 0, degreeCgpa: null, workingSince: '', heightCm: null, languages: [], has: [],
  updatedAt: '',
}

const text = (value: unknown, max: number) => (typeof value === 'string' ? value.trim().slice(0, max) : '')
const words = (value: unknown) =>
  Array.isArray(value) ? [...new Set(value.filter((x): x is string => typeof x === 'string' && /^[a-z0-9 -]{1,30}$/.test(x)))].slice(0, 30) : []
const between = (value: unknown, low: number, high: number) => {
  const n = typeof value === 'string' ? Number.parseFloat(value) : value
  return typeof n === 'number' && Number.isFinite(n) && n >= low && n <= high ? n : null
}
const isDay = (value: string) => /^\d{4}-\d{2}-\d{2}$/.test(value) && new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) === value

/** Details from a file, old browser data or another device, keeping only what makes sense; null when the essentials are missing. */
export function cleanProfile(value: unknown): Profile | null {
  if (!value || typeof value !== 'object') return null
  const v = value as Record<string, unknown>
  const born = text(v.born, 10)
  const state = text(v.state, 60)
  let realDay = false
  try {
    realDay = isDay(born)
  } catch {
    // "2001-02-31" and the like
  }
  if (!realDay || born < '1940-01-01' || born > new Date().toISOString().slice(0, 10) || !STATES.includes(state)) return null
  const degreeKind = DEGREES.some(([code]) => code === v.degreeKind) ? (v.degreeKind as string) : ''
  const workingSince = text(v.workingSince, 7)
  const updatedAt = text(v.updatedAt, 30)
  return {
    name: text(v.name, 80),
    born,
    gender: v.gender === 'female' ? 'female' : 'male',
    ews: v.ews === true,
    state,
    class10: between(v.class10, 0, 100) ?? 0,
    class12: between(v.class12, 0, 100) ?? 0,
    class12Subjects: words(v.class12Subjects),
    degree: text(v.degree, 80) || (DEGREES.find(([code]) => code === degreeKind)?.[1] ?? ''),
    degreeKind,
    degreeSubjects: degreeKind ? words(v.degreeSubjects) : [],
    degreeMarks: between(v.degreeMarks, 0, 100) ?? 0,
    degreeCgpa: between(v.degreeCgpa, 0, 10),
    workingSince: /^\d{4}-(?:0[1-9]|1[0-2])$/.test(workingSince) ? workingSince : '',
    heightCm: between(v.heightCm, 100, 230),
    languages: words(v.languages),
    has: words(v.has),
    updatedAt: /^\d{4}-\d{2}-\d{2}T[\d:.]+Z$/.test(updatedAt) ? updatedAt : '',
  }
}
