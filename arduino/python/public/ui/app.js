import nav from './nav.js'
import camera from './camera.js'
import tree from './tree.js'
import progress from './progress.js'
import reminders from './reminders.js'

nav(camera())
const paint = tree()
const update = progress()
const remind = reminders()
const connection = document.querySelector('#connection')

async function refresh() {
  let data
  try {
    const response = await fetch('/api/state', {signal: AbortSignal.timeout(3000)})
    if (!response.ok) throw Error()
    data = await response.json()
  } catch {
    data = {phase:'paused', posture:'unknown'}
  }
  connection.textContent = !data.online ? '開發板離線' : data.stale ? '等待電腦連線' : '已連線'
  connection.classList.toggle('live', !!data.online && !data.stale)
  paint(data)
  update(data)
  remind(data)
  setTimeout(refresh, 1000)
}
refresh()
