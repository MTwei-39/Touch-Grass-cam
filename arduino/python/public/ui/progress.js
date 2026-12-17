export default function progress() {
  document.querySelector('#progress').innerHTML = `
    <div><small>目前經驗值</small><h2 id="xp" class="tabular-nums">—</h2></div>
    <div><small>下一個目標</small><h2 id="goal">—</h2></div>
    <div class="meter">
      <div class="flex justify-between font-semibold text-sm"><span id="stage">樹木生長進度</span><span id="percent">—</span></div>
      <progress class="w-full" max="100" value="0" aria-label="樹木生長進度"></progress>
    </div>`
  const format = ms => (Math.floor(ms/1000)).toLocaleString('zh-Hant') + ' 點'
  return ({elapsed_ms, goal_ms, stage}) => {
    if (!goal_ms) return
    const pct = elapsed_ms * 100 / goal_ms
    document.querySelector('#xp').textContent = format(elapsed_ms)
    document.querySelector('#goal').textContent = stage >= 8 ? '已達成！' : format(Math.ceil(goal_ms*(stage+1)/8000)*1000)
    document.querySelector('#stage').textContent = `生長階段 ${stage}／8`
    document.querySelector('#percent').textContent = Math.floor(pct) + '%'
    document.querySelector('progress').value = pct
  }
}
