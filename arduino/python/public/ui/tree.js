const phases = {
  paused: '暫停生長',
  growing: '生長中',
  standing: '站立中',
  resting: '休息中',
  withering: '枯萎中',
  complete: '生長完成',
}

const postures = {
  unknown: '未偵測到姿勢',
  sitting: '坐著',
  standing: '站著',
  away: '已離座',
}

export default function tree() {
  let seed = 117
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647
  const repeat = (n, fn) => Array.from({length:n}, (_,i) => fn(i)).join('')
  const forest = (color, y, height) => repeat(85, i => {
    const x = i*18-60
    const h = height*(.35+rand())
    return `<path fill="${color}" transform="translate(${x} ${y-Math.abs(x-700)*.14}) scale(${h/100})" d="M0-100L-16-53H-10L-24-25H-16L-32 0H32L16-25H24L10-53H16Z"/>`
  })
  const crown = [[0,-210,94],[-95,-227,63],[98,-235,70],[-54,-282,79],[54,-290,70],[0,-334,62]]
  document.querySelector('#land').innerHTML = `
    <svg class="scene" viewBox="0 0 1400 550" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <defs>
        <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#9cd9df"/><stop offset=".68" stop-color="#fff5cd"/></linearGradient>
        <linearGradient id="grass" x2=".2" y2="1"><stop stop-color="#dbea84"/><stop offset="1" stop-color="#7bb956"/></linearGradient>
        <g id="cloud" fill="#fffdf0"><ellipse rx="125" ry="13"/><circle cx="-38" cy="-20" r="30"/><circle cy="-33" r="46"/><circle cx="50" cy="-15" r="24"/></g>
      </defs>
      <rect width="1400" height="550" fill="url(#sky)"/>
      <circle cx="1010" cy="143" r="83" fill="#fff7cf" opacity=".32"/>
      <circle cx="1010" cy="143" r="60" fill="#fffad6"/>
      <g class="clouds"><use href="#cloud" transform="translate(310 167) scale(.88)"/><use href="#cloud" transform="translate(1140 203) scale(.72)"/></g>
      <path fill="#96c8b1" d="M0 240Q170 180 405 310Q590 360 880 288T1400 215V500H0Z"/>
      ${forest('#74b49b',410,84)}
      ${forest('#468f77',466,115)}
      <path fill="#9bce68" d="M0 327Q260 356 630 450Q1000 380 1400 324V550H0Z"/>
      <path fill="url(#grass)" d="M0 498Q700 295 1400 498V550H0Z"/>
      <ellipse cx="717" cy="449" rx="149" ry="17" fill="#527c39" opacity=".27"/>
      <g transform="translate(700 450)">
        <g id="growth"><g class="sway">
          <path fill="#75472f" d="M-52 4Q-17-9-21-103L-115-226L-24-152L-7-300L13-163L100-230L20-112Q15-10 52 4Z"/>
          <path fill="#af7042" d="M-21 2Q-6-34-12-110L-57-164L-6-123L-3-208L4-90Q1-19 12 1Z"/>
          ${crown.map(([x,y,r],i)=>`<g transform="translate(${x} ${y})">
            <circle r="${r}" fill="#267348"/>
            ${repeat(72,j=>{
              const a = rand()*6.28, d = Math.sqrt(rand())*r*.92
              const cy = Math.sin(a)*d
              const hue = Math.min(4,Math.max(0,Math.floor(i*.54+rand()*2-cy/r)))
              return `<circle cx="${Math.round(Math.cos(a)*d)}" cy="${Math.round(cy)}" r="${12+rand()*16}" fill="${['#236c45','#34864a','#55a343','#82be42','#b3d94b'][hue]}"/>`
            })}</g>`).join('')}
        </g></g>
      </g>
      ${repeat(155, i=>{
        const x = rand()*1400, y = 463+rand()*92+Math.abs(x-700)*.04
        return `<path transform="translate(${x} ${y})" fill="${i%5 ? '#609d45' : '#fff6c0'}" d="${i%5?'M0 0l-6-11 8 7 7-9-5 13Z':'M0 0q-13-10 0-6q5-12 6 0q11 0 0 6Z'}"/>`
      })}
      ${repeat(10,i=>`<ellipse class="leaf" cx="${520+rand()*360}" cy="210" rx="7" ry="3" fill="#e0e95b" style="animation-delay:-${i*.71}s"/>`)}
    </svg>
    <div class="badge"><small>我的花園</small><h1 id="phase">連線中…</h1></div>
    <span id="pose" class="text-sm font-semibold"></span>`
  return ({stage,phase,posture,gift}) => {
    if (stage != null) document.querySelector('#growth').style.transform = 'scale(' + (.65+stage*.04375) + ')'
    document.querySelector('#phase').textContent = gift ? '已解鎖禮物！' : (phases[phase] ?? '暫停生長')
    document.querySelector('#pose').textContent = postures[posture] ?? '未偵測到姿勢'
  }
}
