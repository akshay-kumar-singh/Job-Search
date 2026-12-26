import { useRef, useState, type FormEvent, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import type { Profile } from '../../types'
import { ageOn, CERTIFICATES, niceDay, todayInIndia } from '../../lib/eligibility'
import { CLASS12_STREAMS, cleanProfile, DEGREE_SUBJECTS, DEGREES, EMPTY_PROFILE, LANGUAGES, STATES } from '../../lib/profile'
import { navigate } from '../../lib/router'
import { Tick } from '../../components/Filters'
import { PageTitle } from '../../components/Layout'

interface Props {
  profile: Profile | null
  onSave: (profile: Profile) => void
}

type Draft = Omit<Profile, 'class10' | 'class12' | 'degreeMarks' | 'degreeCgpa' | 'heightCm'> &
  Record<'class10' | 'class12' | 'degreeMarks' | 'degreeCgpa' | 'heightCm', string>

const shown = (n: number | null) => (n ? String(n) : '')
const toDraft = (p: Profile): Draft => ({
  ...p,
  class10: shown(p.class10), class12: shown(p.class12), degreeMarks: shown(p.degreeMarks), degreeCgpa: shown(p.degreeCgpa), heightCm: shown(p.heightCm),
})
const streamOf = (subjects: string[]) => CLASS12_STREAMS.find(([, , list]) => list.length === subjects.length && list.every((s) => subjects.includes(s)))?.[0] ?? ''

function Field({ label, hint, error, children }: { label: string; hint?: string; error?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-[0.9375rem] font-semibold">{label}</span>
      {children}
      {(error || hint) && <span className={`mt-1 block text-sm ${error ? 'font-semibold text-bad' : 'text-faint'}`}>{error || hint}</span>}
    </label>
  )
}

function Group({ title, text, children }: { title: string; text?: string; children: ReactNode }) {
  return (
    <section className="card grid gap-x-10 gap-y-4 p-5 sm:p-6 md:grid-cols-[13rem_minmax(0,1fr)]">
      <div>
        <h2 className="text-lg font-bold">{title}</h2>
        {text && <p className="mt-1 text-[0.9375rem] text-muted">{text}</p>}
      </div>
      <div className="grid content-start gap-4 sm:grid-cols-2">{children}</div>
    </section>
  )
}

/** The person's own details, used only in their browser to check every government job. */
export default function Details({ profile, onSave }: Props) {
  const [draft, setDraft] = useState<Draft>(() => toDraft(profile ?? EMPTY_PROFILE))
  const [errors, setErrors] = useState<Partial<Record<keyof Draft, string>>>({})
  const [note, setNote] = useState<{ by: 'file' | 'save'; text: string; bad?: boolean } | null>(null)
  const file = useRef<HTMLInputElement>(null)
  const today = todayInIndia()

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) => {
    setDraft((d) => ({ ...d, [key]: value }))
    setErrors((e) => ({ ...e, [key]: undefined }))
    setNote(null)
  }
  const toggle = (key: 'languages' | 'has', value: string, on: boolean) => set(key, on ? [...draft[key], value] : draft[key].filter((x) => x !== value))

  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const wrong: typeof errors = {}
    const mark = (key: 'class10' | 'class12' | 'degreeMarks', needed: boolean) => {
      const n = Number(draft[key])
      if (draft[key] ? !(n >= 30 && n <= 100) : needed) wrong[key] = 'Your marks in %, for example 72.5'
    }
    if (!draft.born || draft.born >= today || ageOn(draft.born, today) > 80) wrong.born = 'Your date of birth'
    if (!draft.state) wrong.state = 'Choose your state'
    mark('class10', true)
    mark('class12', draft.degreeKind !== '')
    mark('degreeMarks', draft.degreeKind !== '')
    if (draft.degreeCgpa && !(Number(draft.degreeCgpa) > 0 && Number(draft.degreeCgpa) <= 10)) wrong.degreeCgpa = 'Out of 10, for example 8.1'
    if (draft.heightCm && !(Number(draft.heightCm) >= 100 && Number(draft.heightCm) <= 230)) wrong.heightCm = 'In cm, for example 170'
    const clean = cleanProfile(draft)
    if (Object.keys(wrong).length || !clean) {
      const form = e.currentTarget
      flushSync(() => {
        setErrors(wrong)
        setNote({ by: 'save', text: 'Please look at the fields marked in red.', bad: true })
      })
      form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus() // takes you to the first of them
      return
    }
    onSave(clean)
    navigate('/govt')
  }

  async function readFile(chosen: File) {
    try {
      const clean = cleanProfile(JSON.parse(await chosen.text()))
      if (!clean) throw new Error()
      setDraft(toDraft(clean))
      setErrors({})
      setNote({ by: 'file', text: 'Your details are filled in below. Look them over, then press Save.' })
    } catch {
      setNote({ by: 'file', text: 'That file does not hold your details. Choose my-details.json.', bad: true })
    }
  }

  const number = (key: 'class10' | 'class12' | 'degreeMarks' | 'degreeCgpa' | 'heightCm', label: string, hint?: string) => (
    <Field label={label} hint={hint} error={errors[key]}>
      <input
        type="text" inputMode="decimal" value={draft[key]} aria-invalid={Boolean(errors[key])} className="field"
        onChange={(e) => set(key, e.target.value.replace(',', '.').replace(/[^\d.]/g, ''))}
      />
    </Field>
  )
  const noteBy = (place: 'file' | 'save') => (
    <p role="status" className={`font-semibold empty:hidden ${note?.bad ? 'text-bad' : 'text-ink'}`}>{note?.by === place && note.text}</p>
  )
  const graduate = draft.degreeKind !== ''

  return (
    <form onSubmit={save} noValidate>
      <PageTitle title={profile ? 'My details' : 'First, your details'}>
        <p>
          {profile
            ? 'Every government job is checked against these. Keep them as they are on your certificates.'
            : 'Fill this in once. After that you only see government jobs that fit your age, education, marks and category.'}
        </p>
        <p className="mt-2">
          Have the file my-details.json?{' '}
          <button type="button" onClick={() => file.current?.click()} className="link">
            Fill in from the file
          </button>
          <input
            ref={file} type="file" accept="application/json,.json" className="hidden" aria-label="Details file"
            onChange={(e) => {
              const chosen = e.target.files?.[0]
              if (chosen) void readFile(chosen)
              e.target.value = ''
            }}
          />
        </p>
        <div className="mt-2">{noteBy('file')}</div>
      </PageTitle>

      <div className="space-y-3">
        <Group title="You">
          <Field
            label="Date of birth" error={errors.born}
            hint={draft.born && draft.born < today ? `${ageOn(draft.born, today)} years old today, ${niceDay(today)}` : 'As on your 10th certificate'}
          >
            <input type="date" value={draft.born} max={today} onChange={(e) => set('born', e.target.value)} aria-invalid={Boolean(errors.born)} className="field" />
          </Field>
          <Field label="Home state" hint="Where your domicile is" error={errors.state}>
            <select value={draft.state} onChange={(e) => set('state', e.target.value)} aria-invalid={Boolean(errors.state)} className="field">
              <option value="">Choose…</option>
              {STATES.map((s) => <option key={s}>{s}</option>)}
            </select>
          </Field>
          <Field label="Gender">
            <select value={draft.gender} onChange={(e) => set('gender', e.target.value as Profile['gender'])} className="field">
              <option value="male">Male</option>
              <option value="female">Female</option>
            </select>
          </Field>
          {number('heightCm', 'Height in cm', 'Only for police, guard and forest posts')}
          <div className="sm:col-span-2">
            <p className="text-[0.9375rem] font-semibold">Category: General</p>
            <Tick label="I have a valid EWS certificate" checked={draft.ews} onChange={(on) => set('ews', on)} />
          </div>
        </Group>

        <Group title="Education" text="Marks in %, as printed on the marksheets.">
          {number('class10', '10th marks')}
          <div className="hidden sm:block" />
          {number('class12', '12th marks')}
          <Field label="12th subjects">
            <select
              value={streamOf(draft.class12Subjects)} className="field"
              onChange={(e) => set('class12Subjects', CLASS12_STREAMS.find(([code]) => code === e.target.value)?.[2] ?? [])}
            >
              {!streamOf(draft.class12Subjects) && <option value="">Choose…</option>}
              {CLASS12_STREAMS.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </Field>
          <Field label="Degree">
            <select value={draft.degreeKind} onChange={(e) => setDraft((d) => ({ ...d, degreeKind: e.target.value, degree: '' }))} className="field">
              {DEGREES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </Field>
          {graduate && (
            <>
              <Field label="Branch or main subject">
                <select value={draft.degreeSubjects[0] ?? 'general'} onChange={(e) => set('degreeSubjects', [e.target.value])} className="field">
                  {DEGREE_SUBJECTS.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
                </select>
              </Field>
              {number('degreeMarks', 'Degree marks', 'Use the % on your certificate')}
              {number('degreeCgpa', 'CGPA out of 10', 'If your college gives one')}
            </>
          )}
        </Group>

        <Group title="Work" text="Many posts ask for years of experience, and most apprenticeships are not for people who have worked for a year.">
          <Field label="Working since" hint="Month of your first full-time job. Leave empty if none.">
            <input type="month" value={draft.workingSince} max={today.slice(0, 7)} onChange={(e) => set('workingSince', e.target.value)} className="field" />
          </Field>
        </Group>

        <Group title="Certificates" text="Tick only what you hold today. Each one opens posts that ask for it.">
          <div className="grid gap-x-6 sm:col-span-2 sm:grid-cols-2">
            {Object.entries(CERTIFICATES).map(([code, name]) => (
              <Tick key={code} label={name} checked={draft.has.includes(code)} onChange={(on) => toggle('has', code, on)} />
            ))}
          </div>
        </Group>

        <Group title="Languages" text="Besides Hindi and English. Jobs in other states often ask for theirs.">
          <div className="grid grid-cols-2 gap-x-6 sm:col-span-2 sm:grid-cols-3">
            {LANGUAGES.map((name) => (
              <Tick key={name} label={name[0].toUpperCase() + name.slice(1)} checked={draft.languages.includes(name)} onChange={(on) => toggle('languages', name, on)} />
            ))}
          </div>
        </Group>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-3">
        <button type="submit" className="btn btn-primary min-h-12 px-6 text-base max-sm:w-full">
          Save and show my jobs
        </button>
        {noteBy('save')}
        <p className="text-sm text-muted">Kept in this browser and in your private online copy, like your applications. Never part of the public job data.</p>
      </div>
    </form>
  )
}
