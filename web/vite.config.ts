import { readFile, stat } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const LOCAL_FILES: Record<string, string> = {
  '/local/my-details.json': '../my-details.json', // your details; private, ignored by git
  '/local/govt.json': '../data/govt.json', // made by "python3 collector/govt.py"
}

/** Lets the app read those two files while developing. They are never part of the built site. */
function localFiles(): Plugin {
  return {
    name: 'local-files',
    apply: 'serve',
    configureServer: (server) => () => {
      server.middlewares.use(async (req, res, next) => {
        const path = (req.originalUrl ?? '').split('?')[0]
        if (!path.startsWith('/local/')) return next()
        res.setHeader('Content-Type', 'application/json; charset=utf-8')
        res.setHeader('Cache-Control', 'no-store')
        try {
          const file = fileURLToPath(new URL(LOCAL_FILES[path] ?? 'missing', import.meta.url))
          const [body, { mtime }] = await Promise.all([readFile(file, 'utf8'), stat(file)])
          // The details carry the time the file was last saved, so the newer of file and browser wins.
          res.end(path.endsWith('my-details.json') ? JSON.stringify({ ...JSON.parse(body), updatedAt: mtime.toISOString() }) : body)
        } catch {
          res.statusCode = 404
          res.end('null')
        }
      })
    },
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss(), localFiles()],
})
