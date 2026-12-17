export default function reminders() {
  const panel = document.querySelector('#reminders')
  panel.innerHTML = `
    <p id="break-reminder" role="status"></p>
    <section id="sitting-reward" aria-labelledby="reward-title" hidden>
      <h2 id="reward-title">恭喜解鎖獎勵！</h2>
      <p>你已連續坐了 24 小時。該起身到戶外摸摸草了！</p>
      <a class="font-semibold" href="https://www.youtube.com/watch?v=dQw4w9WgXcQ">領取獎勵</a>
    </section>`
  const warning = panel.querySelector('#break-reminder')
  const reward = panel.querySelector('#sitting-reward')

  return ({sitting_hours = 0, sitting_reward}) => {
    const message = sitting_hours
      ? `你已連續坐了 ${sitting_hours} 小時。起身到戶外摸摸草吧！`
      : ''
    if (warning.textContent !== message) warning.textContent = message
    if (typeof sitting_reward === 'boolean') reward.hidden = !sitting_reward
  }
}
