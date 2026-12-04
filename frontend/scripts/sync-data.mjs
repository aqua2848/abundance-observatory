import { copyFile, mkdir } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDirectory = dirname(fileURLToPath(import.meta.url))
const frontendDirectory = resolve(scriptDirectory, '..')
const repositoryDirectory = resolve(frontendDirectory, '..')
const observationSource = resolve(repositoryDirectory, 'data/observations/world_bank.json')
const indicatorSource = resolve(repositoryDirectory, 'config/indicators.json')
const milestoneSource = resolve(repositoryDirectory, 'data/milestones/records.json')
const observationTarget = resolve(frontendDirectory, 'public/data/observations/world_bank.json')
const indicatorTarget = resolve(frontendDirectory, 'public/data/indicators.json')
const milestoneTarget = resolve(frontendDirectory, 'public/data/milestones/records.json')

await mkdir(dirname(observationTarget), { recursive: true })
await mkdir(dirname(indicatorTarget), { recursive: true })
await mkdir(dirname(milestoneTarget), { recursive: true })
await copyFile(observationSource, observationTarget)
await copyFile(indicatorSource, indicatorTarget)
await copyFile(milestoneSource, milestoneTarget)
