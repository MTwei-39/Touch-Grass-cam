export default function nav(open) {
  document.querySelector('header').innerHTML = `
    <nav class="mx-auto flex items-center justify-between">
      <strong class="flex items-center gap-2">
        <svg width="34" height="34" viewBox="0 0 36 36" fill="#579441" aria-hidden="true">
          <path d="M18 31Q10 5 34 3Q34 25 21 23L28 10Q19 20 18 31"/>
          <path fill="#194c39" d="M16 32Q17 11 1 12Q2 27 13 26L6 17Q14 23 16 32"/>
        </svg>摸摸草
      </strong>
      <div class="flex items-center gap-2">
        <span id="connection" class="text-sm">連線中…</span>
        <button class="flex items-center gap-2 font-semibold">
          <svg width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><rect x="2" y="5" width="14" height="14" rx="3"/><path d="M16 10l6-4v12l-6-4"/></svg>
          攝影機
        </button>
      </div>
    </nav>`
  document.querySelector('nav button').onclick = open
}
