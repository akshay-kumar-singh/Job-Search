// The app's files import each other without ".ts", as Vite allows; this lets Node find them when it runs the tests.
import { registerHooks } from 'node:module'

registerHooks({
  resolve(specifier, context, next) {
    return next(/^\.\.?\//.test(specifier) && !/\.\w+$/.test(specifier) ? `${specifier}.ts` : specifier, context)
  },
})
