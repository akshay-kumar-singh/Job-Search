import { useCallback, useEffect, useMemo, useState } from 'react'
import type { Status } from './types'
import { navigate, usePath } from './lib/router'
import { useSaved, type Saved } from './lib/storage'
import Toast from './components/Toast'
import Govt from './pages/govt'
import Private from './pages/private'
import Start from './pages/Start'

const TITLES: Record<string, string> = {
  '/': 'Job Search',
  '/private': 'Private tech jobs',
  '/private/companies': 'Fintech companies',
  '/private/applications': 'Private applications',
  '/private/help': 'How the private jobs work',
  '/govt': 'Government jobs for you',
  '/govt/check': 'Government jobs to check',
  '/govt/applications': 'Government applications',
  '/govt/details': 'My details',
  '/govt/help': 'How the government jobs work',
}

export default function App() {
  const path = usePath()
  const saved = useSaved()
  const [last, setLast] = useState<{ id: string; status: Status; title: string; at: number } | null>(null)
  const known = path in TITLES

  useEffect(() => {
    if (!known) navigate('/', { replace: true })
    else document.title = path === '/' ? TITLES[path] : `${TITLES[path]} · Job Search`
  }, [known, path])

  // A job marked applied or hidden leaves the list, so a message says so and offers to undo it.
  const { track } = saved
  const withMessage = useMemo<Saved>(
    () => ({
      ...saved,
      track: (id, job, status) => {
        track(id, job, status)
        setLast({ id, status, title: job.title, at: Date.now() })
      },
    }),
    [saved, track],
  )
  const closeMessage = useCallback(() => setLast(null), [])

  const [, area, page = ''] = path.split('/')
  return (
    <>
      {area === 'private' ? <Private page={page} saved={withMessage} /> : area === 'govt' ? <Govt page={page} saved={withMessage} /> : <Start profile={saved.profile} />}
      {last && (
        <Toast
          key={last.at}
          text={`${last.status === 'Applied' ? 'Marked as applied' : 'Hidden'}: ${last.title}`}
          onUndo={() => {
            saved.remove(last.id)
            setLast(null)
          }}
          onClose={closeMessage}
        />
      )}
    </>
  )
}
