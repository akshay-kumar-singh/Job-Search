import { useSyncExternalStore, type AnchorHTMLAttributes, type MouseEvent } from 'react'

// The site has a handful of pages, so a few lines around the browser's history are all the routing it needs.

const listeners = new Set<() => void>()
const changed = () => listeners.forEach((tell) => tell())

function subscribe(tell: () => void) {
  if (!listeners.size) window.addEventListener('popstate', changed)
  listeners.add(tell)
  return () => {
    listeners.delete(tell)
    if (!listeners.size) window.removeEventListener('popstate', changed)
  }
}

/** The page's path without a trailing slash: "/", "/private", "/govt/check". */
export const usePath = () => useSyncExternalStore(subscribe, () => location.pathname.replace(/\/+$/, '') || '/')

export function navigate(to: string, { replace = false } = {}) {
  history[replace ? 'replaceState' : 'pushState'](null, '', to)
  window.scrollTo(0, 0)
  changed()
}

/** A normal link that changes the page without loading the site again. */
export function Link({ to, onClick, ...rest }: AnchorHTMLAttributes<HTMLAnchorElement> & { to: string }) {
  function follow(e: MouseEvent<HTMLAnchorElement>) {
    onClick?.(e)
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return // let the browser open a new tab
    e.preventDefault()
    navigate(to)
  }
  return <a href={to} onClick={follow} {...rest} />
}
