export default function camera() {
  const modal = document.querySelector('dialog')
  modal.innerHTML = `
    <div class="flex justify-between items-center"><h2 id="camera-title">攝影機預覽</h2>
      <button aria-label="關閉預覽" id="close">×</button></div>
    <form novalidate>
      <label for="pin">請在 App Lab 啟動應用程式後的 5 分鐘內，輸入執行記錄顯示的 6 位數配對碼。</label>
      <input class="w-full" id="pin" type="password" inputmode="numeric" required pattern="[0-9]{6}" maxlength="6" autocomplete="off">
      <button class="w-full font-semibold">開啟預覽</button>
    </form>
    <p role="status"></p>
    <img class="rounded-2xl w-full" hidden alt="電腦攝影機的即時畫面">`
  const form = modal.querySelector('form')
  const status = modal.querySelector('p')
  const img = modal.querySelector('img')
  const pairingErrors = {
    pin_unavailable: '配對碼已過期或鎖定。請在 App Lab 重新啟動應用程式。',
    incorrect_pin: '配對碼錯誤。請查看 App Lab 的執行記錄。',
  }
  let token, controller, timer
  function clear() {
    if (img.src) URL.revokeObjectURL(img.src)
    img.removeAttribute('src')
    img.hidden = true
  }
  modal.querySelector('#close').onclick = () => modal.close()
  modal.onclose = () => {
    controller.abort()
    clearTimeout(timer)
    form.reset()
    clear()
  }
  async function run(signal, pin) {
    form.hidden = true
    let error = '無法連線到開發板，請稍後再試。'
    try {
      if (!token) {
        status.textContent = '配對中…'
        const res = await fetch('/api/pair/viewer', {
          method:'POST', headers:{Authorization:'Bearer ' + pin}, signal
        })
        const data = await res.json()
        if (signal.aborted) return
        if (!res.ok) {
          error = pairingErrors[data.code] ?? '配對失敗。請確認配對碼，或重新啟動應用程式。'
          return
        }
        token = data.token
      }
      const res = await fetch('/api/frame', {headers:{Authorization:'Bearer ' + token}, signal})
      if (signal.aborted) return
      if (res.status === 403) {
        token = null
        error = '預覽連線已結束。請輸入有效的配對碼重新配對。'
        return
      }
      if (!res.ok) {
        error = res.status === 404 ? '等待電腦傳送畫面，請確認 pc/image.py 正在執行…' : '暫時無法預覽攝影機。'
        return
      }
      const blob = await res.blob()
      if (signal.aborted) return
      clear()
      img.src = URL.createObjectURL(blob)
      img.hidden = false
      status.textContent = '即時預覽'
      error = null
    } catch {
      // Show the localized connection error even when fetch throws.
    } finally {
      if (!signal.aborted) {
        if (error) {
          clear()
          status.textContent = error
        }
        form.hidden = !!token
        if (token) timer = setTimeout(() => run(signal), 500)
      }
    }
  }
  form.onsubmit = event => {
    event.preventDefault()
    const pin = form.elements.pin.value
    if (!/^[0-9]{6}$/.test(pin)) {
      status.textContent = '請輸入 6 位數字。'
      return
    }
    run(controller.signal, pin)
    form.reset()
  }
  return () => {
    controller = new AbortController()
    status.textContent = ''
    form.hidden = !!token
    modal.showModal()
    if (token) run(controller.signal)
  }
}
