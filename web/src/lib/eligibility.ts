import type { AgeLimit, Condition, GovtJob, GovtPost, Profile } from '../types'

// Decides whether a government post suits a person. Three answers:
//   yes - everything the listing asks for is met
//   ask - nothing rules it out, but something must be checked in the official notification
//   no  - at least one condition is not met
// The rules are strict on purpose: anything not understood is "ask", never "yes".

export type Verdict = 'yes' | 'ask' | 'no'
export type Topic = 'Age' | 'Education' | 'Marks' | 'Seats' | 'Place' | 'Experience' | 'Skills' | 'Physical' | 'Other'
export type Level = 'graduate' | '12th' | '10th'

export interface Check {
  topic: Topic
  verdict: Verdict
  text: string
  unknown?: true // a "no" only because the listing says too little
}

export interface PostMatch {
  post: GovtPost
  verdict: Verdict
  checks: Check[]
  notes: string[] // things to know that do not decide anything (a typing test, a local language)
  level: Level | null
  ownSubject: boolean // the post asks for the person's own subject by name
}

export interface JobMatch {
  job: GovtJob
  verdict: Verdict
  posts: PostMatch[] // best first; only those with the job's verdict
  checks: Check[] // of the best post
  notes: string[]
  ownSubject: boolean
  level: Level | null
  seats: number | null // general seats in those posts, when the listing gives them
}

const RANK: Record<Verdict, number> = { yes: 0, ask: 1, no: 2 }
const worst = (checks: { verdict: Verdict }[]): Verdict =>
  checks.reduce<Verdict>((v, c) => (RANK[c.verdict] > RANK[v] ? c.verdict : v), 'yes')

const SUBJECT_NAMES: Record<string, string> = {
  computer: 'Computer Science / IT', electronics: 'Electronics', electrical: 'Electrical', instrumentation: 'Instrumentation',
  mechanical: 'Mechanical', civil: 'Civil', chemical: 'Chemical', metallurgy: 'Metallurgy', mining: 'Mining', aerospace: 'Aerospace',
  textile: 'Textile', fire: 'Fire and safety', food: 'Food technology', biotech: 'Biotechnology', environment: 'Environment',
  agriculture: 'Agriculture', biology: 'Biology', geology: 'Geology', maths: 'Maths', statistics: 'Statistics', physics: 'Physics',
  chemistry: 'Chemistry', science: 'Science', commerce: 'Commerce', economics: 'Economics', management: 'Management',
  social: 'Social work', arts: 'Arts', language: 'a language', 'fine art': 'Fine arts', 'home science': 'Home science', law: 'Law',
  medicine: 'Medicine', nursing: 'Nursing', pharmacy: 'Pharmacy', education: 'Education', library: 'Library science',
  journalism: 'Journalism', architecture: 'Architecture', engineering: 'Engineering', general: 'a non-engineering stream',
}
const DEGREES: Record<string, string> = {
  btech: 'B.E. / B.Tech', bca: 'BCA', bsc: 'B.Sc', bcom: 'B.Com', ba: 'BA', bba: 'BBA', bsw: 'BSW', blib: 'B.Lib', law: 'LLB', other: 'another degree',
}
/** Certificates people often have but this site cannot know about; the rest are treated as "no" unless ticked. */
export const CERTIFICATES: Record<string, string> = {
  ccc: 'CCC certificate', olevel: 'O Level / A Level certificate', 'computer-course': 'Computer course certificate (DCA, ADCA…)',
  typing: 'Typing certificate', licence: 'Driving licence (LMV)', 'employment-exchange': 'Employment exchange registration',
  tally: 'Tally', gate: 'GATE score', 'upsssc-pet': 'UPSSSC PET score', ncc: 'NCC certificate', shorthand: 'Shorthand (stenography)',
  'licence-heavy': 'Heavy vehicle licence', net: 'NET / JRF',
}
/** State jobs outside the home state: what they normally ask for. A person who has it still has to check the notice. */
const STATE_LANGUAGE: Record<string, string> = {
  'Andhra Pradesh': 'Telugu', Assam: 'Assamese', Goa: 'Konkani', Gujarat: 'Gujarati', Karnataka: 'Kannada', Kerala: 'Malayalam',
  Maharashtra: 'Marathi', Manipur: 'Manipuri', Mizoram: 'Mizo', Odisha: 'Odia', Puducherry: 'Tamil', Punjab: 'Punjabi', Sikkim: 'Nepali',
  'Tamil Nadu': 'Tamil', Telangana: 'Telugu', Tripura: 'Bengali', 'West Bengal': 'Bengali',
}
const RESIDENTS_ONLY = [
  'Andaman and Nicobar', 'Arunachal Pradesh', 'Dadra and Nagar Haveli and Daman and Diu', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Meghalaya', 'Nagaland',
]
const COMPUTER_POST = /computer|software|\bIT\b|information tech|\bdata\b|programm|developer|\bweb\b|network|cyber|\bAI\b|machine learning|\bDEO\b|systems? (?:analyst|admin|engineer|assistant)/i
const COMMON = ['ccc', 'olevel', 'computer-course', 'licence', 'employment-exchange', 'tally']

const list = (names: string[], max = 4) => {
  const shown = names.slice(0, max)
  const rest = names.length - shown.length
  return shown.length > 1 && !rest ? `${shown.slice(0, -1).join(', ')} or ${shown.at(-1)}` : shown.join(', ') + (rest ? ` or ${rest} more` : '')
}

// ---------------------------------------------------------------- dates

export function addYears(day: string, years: number): string {
  const [y, m, d] = day.split('-').map(Number)
  const t = new Date(Date.UTC(y + years, m - 1, d))
  return t.toISOString().slice(0, 10)
}

export function addDays(day: string, days: number): string {
  return new Date(Date.parse(`${day}T00:00:00Z`) + days * 86_400_000).toISOString().slice(0, 10)
}

/** Completed years on a day. */
export function ageOn(born: string, day: string): number {
  const years = Number(day.slice(0, 4)) - Number(born.slice(0, 4))
  return day.slice(5) >= born.slice(5) ? years : years - 1
}

/** Years worked by a day, from a "YYYY-MM" start. */
export function yearsWorked(since: string, day: string): number {
  if (!/^\d{4}-\d{2}/.test(since)) return 0
  const months = (Number(day.slice(0, 4)) - Number(since.slice(0, 4))) * 12 + Number(day.slice(5, 7)) - Number(since.slice(5, 7))
  return Math.max(0, months) / 12
}

/** Today in India, where every one of these jobs closes. */
export function todayInIndia(now = new Date()): string {
  return new Date(now.getTime() + 5.5 * 3_600_000).toISOString().slice(0, 10)
}

export const niceDay = (day: string) =>
  new Date(`${day}T00:00:00Z`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })

// ---------------------------------------------------------------- one condition at a time

function checkAge(age: AgeLimit, me: Profile, closes: string): Check {
  const say = (verdict: Verdict, text: string): Check => ({ topic: 'Age', verdict, text })
  if (age.born_from || age.born_to) {
    const inside = (!age.born_from || me.born >= age.born_from) && (!age.born_to || me.born <= age.born_to)
    const range = age.born_from && age.born_to ? `between ${niceDay(age.born_from)} and ${niceDay(age.born_to)}`
      : age.born_from ? `on or after ${niceDay(age.born_from)}` : `on or before ${niceDay(age.born_to!)}`
    if (inside) return say('yes', `Born ${range}`)
    return say(age.varies ? 'ask' : 'no', `For people born ${range}`)
  }
  const max = age.max ?? []
  const min = age.min ?? []
  if (age.none) return say('yes', 'No age limit in the notification')
  if (!max.length) return say('ask', 'The listing gives no upper age limit')
  const limit = min.length ? `${min[0]} to ${max.at(-1)} years` : `Up to ${max.at(-1)} years`
  const first = age.on ?? closes
  const last = age.on ?? addDays(closes, 90) // no cut-off date given: it is usually the last date or the interview
  const mine = ageOn(me.born, first)
  if (first >= addYears(me.born, max.at(-1)!)) return say('no', `${limit}; you are ${mine}`)
  if (last < addYears(me.born, min.at(0) ?? 0)) return say('no', `${limit}; you are ${mine}`)
  const spread = max.length > 1 && max[0] !== max[1]
  if (spread && last >= addYears(me.born, max[0])) return say('ask', `The age limit is ${max[0]} to ${max[1]} years depending on the post; you are ${mine}`)
  if (last >= addYears(me.born, max[0])) return say('ask', `${limit}, and you turn ${max[0]} on ${niceDay(addYears(me.born, max[0]))}: check the date it is counted on`)
  if (min.length > 1 && first < addYears(me.born, min.at(-1)!)) return say('ask', `The minimum age is ${min[0]} to ${min.at(-1)} depending on the post; you are ${mine}`)
  if (age.varies) return say('ask', `Up to ${max[0]} years, lower for some posts; you are ${mine}`)
  const shown = min.length ? `${min[0]} to ${max[0]} years` : `Up to ${max[0]} years`
  return say('yes', `${shown}${age.on ? ` on ${niceDay(age.on)}` : ''}; you are ${mine}`)
}

function marks(needed: number | undefined, mine: number, what: string): Check[] {
  if (!needed || needed <= 33) return []
  return [mine >= needed
    ? { topic: 'Marks', verdict: 'yes', text: `${needed}% in ${what}; you have ${mine}%` }
    : { topic: 'Marks', verdict: 'no', text: `Needs ${needed}% in ${what}; you have ${mine}%` }]
}

interface Context {
  me: Profile
  post: GovtPost
  job: GovtJob
  day: string // the day the application closes
  notes: string[]
}

/** The checks one condition leads to; [] when it needs nothing said. */
function check(c: Condition, { me, post, job, day, notes }: Context): Check[] {
  const say = (topic: Topic, verdict: Verdict, text: string): Check[] => [{ topic, verdict, text }]
  switch (c.need) {
    case 'degree': {
      const names = [...c.in].sort((a, b) => Number(me.degreeSubjects.includes(b)) - Number(me.degreeSubjects.includes(a))).map((s) => SUBJECT_NAMES[s] ?? s)
      const wanted = c.kind && c.kind !== 'btech' ? DEGREES[c.kind] : ''
      const own = me.degreeSubjects.filter((s) => c.in.includes(s))
      const engineer = me.degreeKind === 'btech'
      let result: Check[]
      if (c.kind === '' || c.kind === me.degreeKind) {
        const base = c.kind === '' ? 'Graduate' : DEGREES[c.kind]
        if (own.length) result = say('Education', 'yes', `${base} in ${list(names)}`)
        else if (c.in.includes('any')) result = say('Education', 'yes', 'Graduate in any subject')
        else if (c.in.includes('engineering') && engineer) result = say('Education', 'yes', 'B.E. / B.Tech in any branch')
        else if (c.in.includes('related')) result = say('Education', 'ask', `${base} in a "relevant" subject: check that ${me.degree} counts`)
        else result = say('Education', 'no', `For graduates in ${list(names)}`)
      } else if (own.length && ['bca', 'bsc', 'btech'].includes(c.kind)) {
        result = say('Education', 'ask', `Asks for ${c.kind === 'bsc' ? 'B.Sc (Computer Science / IT)' : DEGREES[c.kind]}: check that ${me.degree} is accepted`)
      } else {
        result = say('Education', 'no', `Needs ${wanted || DEGREES[c.kind]}`)
      }
      if (result[0].verdict === 'no') return result
      if (c.cgpa && !c.percent) {
        const mine = me.degreeCgpa ?? me.degreeMarks / 10
        result.push({ topic: 'Marks', verdict: mine >= c.cgpa ? 'yes' : 'no', text: `${mine >= c.cgpa ? '' : 'Needs '}CGPA ${c.cgpa} in the degree; you have ${mine}` })
      }
      return [...result, ...marks(c.percent, me.degreeMarks, 'the degree')]
    }
    case 'class12': {
      const need = c.with ?? []
      const has = (s: string) => me.class12Subjects.includes(s) || s === 'language'
      const text = need.length ? `12th with ${list(need.map((s) => SUBJECT_NAMES[s] ?? s))}` : '12th pass'
      if (need.length && !need.some(has)) return say('Education', need.includes('computer') ? 'ask' : 'no', `Needs ${text}`)
      if (need.includes('biology') && !has('biology') && !need.includes('maths')) return say('Education', 'no', `Needs ${text}`)
      return [...say('Education', 'yes', text), ...marks(c.percent, me.class12, '12th')]
    }
    case 'class10':
      return [...say('Education', 'yes', '10th pass'), ...marks(c.percent, me.class10, '10th')]
    case 'class8':
      return say('Education', 'yes', 'Below 10th level')
    case 'higher':
      return say('Education', 'no', `Needs ${c.name === 'CA, CS or CMA' ? c.name : `a ${c.name}`}`)
    case 'course':
      return say('Education', 'no', `Needs ${c.name}`)
    case 'cert':
      if (me.has.includes(c.name)) return say('Skills', 'yes', CERTIFICATES[c.name] ?? c.name)
      return COMMON.includes(c.name)
        ? say('Skills', 'ask', `Needs: ${CERTIFICATES[c.name] ?? c.name}. If you have it, tick it in My details`)
        : say('Skills', 'no', `Needs: ${CERTIFICATES[c.name] ?? c.name}`)
    case 'typing':
      notes.push('Has a typing test')
      return []
    case 'computer':
      return []
    case 'language':
      if (['hindi', 'english', 'devnagari', 'devanagari'].includes(c.name)) return []
      if (c.name === 'local') {
        if (job.place && job.place !== me.state) return say('Skills', 'ask', 'Needs the local language of the state')
        notes.push('You need to know the local language of the place you apply for')
        return []
      }
      return me.languages.includes(c.name) ? [] : say('Skills', 'no', `Needs ${c.name[0].toUpperCase()}${c.name.slice(1)}`)
    case 'experience': {
      const mine = yearsWorked(me.workingSince, day)
      if (!c.years) return say('Experience', 'ask', c.years === null ? 'Asks for work experience, but the listing does not say how much' : 'Asks for some experience in this kind of work: check that yours counts')
      const years = c.years < 1 ? `${Math.round(c.years * 12)} months` : `${c.years} year${c.years === 1 ? '' : 's'}`
      if (mine < c.years) return say('Experience', 'no', `Needs ${years} of experience`)
      return say('Experience', 'ask', `Needs ${years} of experience in this kind of work: check that yours counts`)
    }
    case 'fresher':
      return yearsWorked(me.workingSince, day) >= 1
        ? say('Experience', 'no', 'Not for people who have worked for a year or more')
        : say('Experience', 'yes', 'For people with less than a year of work')
    case 'gender':
      return c.name === me.gender ? [] : say('Other', 'no', c.name === 'female' ? 'For women only' : 'For men only')
    case 'physical': {
      if (!c.height) {
        if (/run|race|km|metre|jump|\bPET\b|endurance|physical (?:test|efficien)/i.test(c.text) && !/height|chest|vision|eye/i.test(c.text)) {
          notes.push('Has a physical test')
          return []
        }
        return say('Physical', 'ask', `Physical standard: ${c.text}`)
      }
      if (me.heightCm === null) return say('Physical', 'ask', `Needs a height of ${c.height} cm. Add yours in My details`)
      return say('Physical', me.heightCm >= c.height ? 'yes' : 'no', `Height ${c.height} cm; you are ${me.heightCm} cm`)
    }
    case 'residents': {
      const small = /village|ward|panchayat|saja|saza|gram|circle|block|tehsil|taluk|district|zilla|ghatak/i.test(c.text)
      if (!small && (job.place === me.state || c.text.includes(me.state))) return say('Place', 'yes', `For residents of ${me.state}`)
      return say('Place', job.place === me.state ? 'ask' : 'no', `For local residents: ${c.text}`)
    }
    case 'not-graduate':
      return me.degreeKind ? say('Education', 'no', 'Graduates cannot apply') : []
    case 'group':
      return say('Other', 'no', `Only for ${c.name}`)
    case 'reserved':
      return say('Seats', 'no', 'Only for reserved categories')
    case 'details': // too little to go by, unless the post itself is clearly in the person's field
      return [{
        topic: 'Education', text: 'The listing does not give the qualification', unknown: true,
        verdict: me.degreeSubjects.includes('computer') && COMPUTER_POST.test(post.name) ? 'ask' : 'no',
      }]
    case 'unclear':
      return say('Other', 'ask', `Check this line: “${c.text}”`)
    case 'postwise':
      return [] // looked at in matchPost, where the matched degree is known
  }
}

const LEVEL: Partial<Record<Condition['need'], Level>> = { degree: 'graduate', class12: '12th', class10: '10th', class8: '10th' }
const LEVELS: Level[] = ['10th', '12th', 'graduate']

export function matchPost(post: GovtPost, job: GovtJob, me: Profile, today: string): PostMatch {
  const day = job.closes || job.opens || today
  const notes: string[] = []
  const checks: Check[] = [checkAge(post.age, me, day)]
  let level: Level | null = null
  let ownSubject = false
  let postwise = false
  for (const clause of post.needs) {
    // The best alternative of the clause decides it.
    let best: { checks: Check[]; notes: string[]; verdict: Verdict; way: Condition[] } | null = null
    for (const way of clause) {
      const wayNotes: string[] = []
      const found = way.flatMap((c) => check(c, { me, post, job, day, notes: wayNotes }))
      const verdict = worst(found)
      if (!best || RANK[verdict] < RANK[best.verdict]) best = { checks: found, notes: wayNotes, verdict, way }
    }
    if (!best) continue
    checks.push(...best.checks)
    notes.push(...best.notes)
    for (const c of best.way) {
      if (c.need === 'postwise') postwise = true
      const at = LEVEL[c.need]
      if (at && best.verdict !== 'no' && (!level || LEVELS.indexOf(at) > LEVELS.indexOf(level))) level = at
      if (c.need === 'degree' && me.degreeSubjects.some((s) => c.in.includes(s))) ownSubject = true
    }
  }
  if (postwise && !ownSubject) checks.push({ topic: 'Education', verdict: 'ask', text: 'The qualification differs by post: check the one for yours' })
  else if (postwise) notes.push('Some of the seats are for other subjects')

  if (post.general === 0 && !(me.ews && post.ews)) checks.push({ topic: 'Seats', verdict: 'no', text: 'No general seats: all are reserved' })
  else if (post.general) checks.push({ topic: 'Seats', verdict: 'yes', text: `${post.general.toLocaleString('en-IN')} general seat${post.general === 1 ? '' : 's'}${me.ews && post.ews ? ` and ${post.ews} EWS` : ''}` })
  else if (post.general === 0) checks.push({ topic: 'Seats', verdict: 'yes', text: `${post.ews} EWS seat${post.ews === 1 ? '' : 's'}` })
  else if (job.type === 'Regular') notes.push('The listing does not say how many seats are for the general category')

  if (job.place === '?') checks.push({ topic: 'Place', verdict: 'ask', text: 'Check which state this post is for' })
  else if (!job.place) checks.push({ topic: 'Place', verdict: 'yes', text: 'Open to all of India' })
  else if (job.place === me.state) checks.push({ topic: 'Place', verdict: 'yes', text: `${job.place}, your home state` })
  else if (RESIDENTS_ONLY.includes(job.place))
    checks.push(ownSubject && job.type === 'Contract' // project posts for engineers are often open to everyone
      ? { topic: 'Place', verdict: 'ask', text: `${job.place} post: check that people from other states can apply` }
      : { topic: 'Place', verdict: 'no', text: `${job.place} posts are normally only for its residents` })
  else if (STATE_LANGUAGE[job.place] && !me.languages.includes(STATE_LANGUAGE[job.place].toLowerCase()))
    checks.push(ownSubject && job.type === 'Contract'
      ? { topic: 'Place', verdict: 'ask', text: `${job.place} post: check whether ${STATE_LANGUAGE[job.place]} is needed` }
      : { topic: 'Place', verdict: 'no', text: `${job.place} posts normally need ${STATE_LANGUAGE[job.place]}` })
  else checks.push({ topic: 'Place', verdict: 'ask', text: `${job.place} post: check that people from other states can apply` })

  if (job.type === 'Apprentice' && yearsWorked(me.workingSince, day) >= 1 && !checks.some((c) => c.topic === 'Experience'))
    checks.push({ topic: 'Experience', verdict: 'ask', text: 'Apprenticeships usually do not take people who have worked for a year or more' })
  if (job.caution) checks.push({ topic: 'Other', verdict: 'ask', text: `Part of the listing is only for ${job.caution}: check that others can apply` })

  const seen = new Set<string>()
  const unique = checks.filter((c) => !seen.has(c.text) && seen.add(c.text))
  return { post, verdict: worst(unique), checks: unique, notes: [...new Set(notes)], level, ownSubject }
}

const plainWords = (name: string) => new Set(name.toLowerCase().replace(/\(.*?\)/g, ' ').split(/[^a-z0-9]+/).filter((w) => w && !/^(?:posts?|the|of|and|for|in)$/.test(w)))

function sameName(a: string, b: string): boolean {
  const [x, y] = [plainWords(a), plainWords(b)]
  const both = [...x].filter((w) => y.has(w)).length
  return both > 0 && both / Math.max(x.size, y.size) >= 0.6
}

/**
 * The same opening on a second site. What that site states outright (years of experience, who the job is limited to)
 * rules a post out here too; any other difference turns "yes" into "ask".
 */
function secondOpinion(mine: PostMatch, job: GovtJob, me: Profile, today: string): PostMatch {
  const other = job.other
  if (!other || mine.verdict === 'no') return mine
  const add = (verdict: Verdict, topic: Topic, text: string): PostMatch =>
    ({ ...mine, verdict, checks: [...mine.checks, { topic, verdict, text: `${other.source.name}: ${text}` }] })
  if (other.closed_to) return add('no', 'Other', `only for ${other.closed_to}`)
  const named = other.posts.filter((p) => sameName(p.name, mine.post.name))
  const twins = (named.length ? named : job.posts.length === 1 || other.posts.length === 1 ? other.posts : [])
    .map((p) => matchPost(p, { ...job, caution: other.caution }, me, today))
  if (!twins.length) return mine
  const against = (hard: boolean) => twins.map((t) => t.checks.find((c) =>
    c.verdict === 'no' && !c.unknown && (hard ? c.topic === 'Experience' || c.topic === 'Place' || c.topic === 'Other' : true)))
  const ruledOut = against(true)
  if (ruledOut.every(Boolean)) return add('no', ruledOut[0]!.topic, ruledOut[0]!.text)
  if (mine.verdict !== 'yes') return mine
  const differs = against(false)
  if (differs.every(Boolean)) return add('ask', differs[0]!.topic, differs[0]!.text)
  const asks = twins.map((t) => t.checks.find((c) => c.verdict === 'ask' && (c.topic === 'Experience' || (c.topic === 'Age' && !c.text.startsWith('The listing')))))
  return asks.every(Boolean) ? add('ask', asks[0]!.topic, asks[0]!.text) : mine
}

/** A post with the seat numbers of the second site, when the first gives none for it. */
function withSeats(post: GovtPost, job: GovtJob): GovtPost {
  if (post.general !== null || !job.other) return post
  const same = job.other.posts.filter((p) => sameName(p.name, post.name))
  return same.length === 1 && same[0].general !== null ? { ...post, general: same[0].general, ews: same[0].ews } : post
}

export function matchJob(job: GovtJob, me: Profile, today = todayInIndia()): JobMatch {
  const closed = Boolean(job.closes) && job.closes < today
  const open = (p: PostMatch) => p.checks.filter((c) => c.verdict !== 'yes').length
  const all = job.posts.map((p) => secondOpinion(matchPost(withSeats(p, job), job, me, today), job, me, today))
  all.sort((a, b) => RANK[a.verdict] - RANK[b.verdict] || open(a) - open(b) || Number(b.ownSubject) - Number(a.ownSubject))
  const verdict: Verdict = closed || !all.length ? 'no' : all[0].verdict
  const posts = all.filter((p) => p.verdict === all[0].verdict)
  const best = posts[0]
  const seats = posts.reduce<number | null>((sum, p) => (p.post.general === null ? sum : (sum ?? 0) + p.post.general), null)
  return {
    job, verdict, posts, checks: best?.checks ?? [], notes: best?.notes ?? [],
    ownSubject: posts.some((p) => p.ownSubject), level: best?.level ?? null, seats,
  }
}
