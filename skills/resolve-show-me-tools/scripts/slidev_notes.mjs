// Use the presentation workspace's parser, including src ranges and disabled slides.
import { createRequire } from 'node:module'
import { dirname, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const entry = resolve(process.argv[2])
const root = dirname(entry)
const require = createRequire(resolve('package.json'))
const { load } = await import(pathToFileURL(require.resolve('@slidev/parser/fs')))
const deck = await load({ roots: [root], userRoot: root, allowedRoots: [root] }, entry)
const errors = Object.values(deck.markdownFiles).flatMap(md => md.errors ?? [])
if (errors.length)
  throw new Error(errors.map(e => e.message).join('\n'))
console.log(JSON.stringify(deck.slides.map(s => s.note ?? '')))
