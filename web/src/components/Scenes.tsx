// The two pictures of the start page: office towers for private jobs, a domed secretariat for government jobs. They share
// one ground line, so side by side they read as one street.

const Windows = ({ id, fill, w, h, dx, dy }: { id: string; fill: string; w: number; h: number; dx: number; dy: number }) => (
  <pattern id={id} width={dx} height={dy} patternUnits="userSpaceOnUse">
    <rect x={(dx - w) / 2} y={(dy - h) / 2} width={w} height={h} rx="1" fill={fill} />
  </pattern>
)

export function Towers({ className }: { className?: string }) {
  const tower = (x: number, w: number, h: number, fill: string, windows?: string) => (
    <g key={x}>
      <rect x={x} y={360 - h} width={w} height={h} fill={fill} />
      {windows && <rect x={x + 8} y={360 - h + 12} width={w - 16} height={h - 12} fill={`url(#${windows})`} />}
    </g>
  )
  return (
    <svg viewBox="0 0 640 372" preserveAspectRatio="xMidYMax slice" aria-hidden className={className}>
      <defs>
        <Windows id="far" fill="#3f5de6" w={8} h={5} dx={16} dy={14} />
        <Windows id="mid" fill="#c4cffb" w={9} h={9} dx={18} dy={20} />
        <Windows id="near" fill="#2446d8" w={13} h={9} dx={20.5} dy={19} />
      </defs>
      <g>{[[-10, 74, 150], [70, 62, 214], [196, 70, 176], [292, 60, 250], [430, 80, 200], [540, 56, 232], [600, 60, 160]].map(([x, w, h]) => tower(x, w, h, '#2f4fdc', 'far'))}</g>
      <path d="M322 110V72" stroke="#2f4fdc" strokeWidth="5" />
      <g>
        {tower(20, 90, 132, '#5b76ee', 'mid')}
        <path d="M150 360V176l108-40v224z" fill="#5b76ee" />
        <rect x="159" y="184" width="90" height="176" fill="url(#mid)" />
        {tower(486, 108, 146, '#5b76ee', 'mid')}
      </g>
      <g>
        <rect x="340" y="104" width="124" height="256" fill="#eef1ff" />
        <path d="M426 104h38v256h-38z" fill="#d3dbfc" />
        <rect x="350" y="118" width="103" height="206" fill="url(#near)" />
        <path d="M386 360v-24h32v24z" fill="#16287f" />
        <rect x="250" y="286" width="90" height="74" fill="#dde4fe" />
        <rect x="260" y="298" width="72" height="22" fill="#2446d8" />
        <path d="M282 360v-28h26v28z" fill="#16287f" />
      </g>
      <g fill="#16287f">
        <circle cx="132" cy="332" r="17" />
        <rect x="130" y="340" width="4" height="22" />
        <circle cx="486" cy="336" r="14" />
        <rect x="484" y="344" width="4" height="18" />
        <circle cx="612" cy="330" r="19" />
        <rect x="610" y="342" width="4" height="20" />
      </g>
      <rect x="-200" y="360" width="1040" height="12" fill="#142470" />
    </svg>
  )
}

export function Secretariat({ className }: { className?: string }) {
  const columns = Array.from({ length: 15 }, (_, i) => 121 + i * 28)
  const pavilion = (x: number) => (
    <g key={x}>
      <path d={`M${x - 24} 188c0-34 48-34 48 0z`} fill="#bfe0d0" />
      <path d={`M${x + 4} 163.5c12 3 20 11 20 24.5h-20z`} fill="#93c7ae" />
      <rect x={x - 28} y="188" width="56" height="8" fill="#eef7f2" />
      <rect x={x - 22} y="196" width="44" height="18" fill="#bfe0d0" />
      <path d={`M${x} 164v-12`} stroke="#eef7f2" strokeWidth="3" />
    </g>
  )
  return (
    <svg viewBox="0 0 640 372" preserveAspectRatio="xMidYMax meet" aria-hidden overflow="visible" className={className}>
      <g fill="#0f7a53">
        {[[20, 296, 58], [84, 322, 42], [560, 318, 46], [622, 292, 62]].map(([x, y, r]) => (
          <circle key={x} cx={x} cy={y} r={r} />
        ))}
      </g>
      <path d="M320 74V6" stroke="#eef7f2" strokeWidth="4" strokeLinecap="round" />
      <path d="M322 8h44v10h-44z" fill="#ff9933" />
      <path d="M322 18h44v10h-44z" fill="#fff" />
      <path d="M322 28h44v10h-44z" fill="#138808" />
      <circle cx="344" cy="23" r="3.6" fill="none" stroke="#1a3a8f" strokeWidth="1.3" />
      <path d="M250 142c0-92 140-92 140 0z" fill="#eef7f2" />
      <path d="M326 73.5c40 3 64 28 64 68.5h-40c2-34-6-56-24-68.5z" fill="#bfe0d0" />
      <rect x="240" y="142" width="160" height="10" fill="#bfe0d0" />
      <rect x="252" y="152" width="136" height="38" fill="#eef7f2" />
      <g fill="#0b6b48">{[264, 286, 308, 330, 352].map((x) => <path key={x} d={`M${x} 190v-20a7 7 0 0 1 14 0v20z`} />)}</g>
      {[142, 498].map(pavilion)}
      <rect x="90" y="214" width="460" height="16" fill="#eef7f2" />
      <rect x="226" y="190" width="188" height="24" fill="#d8ece2" />
      <rect x="104" y="230" width="432" height="98" fill="#4f9f7f" />
      <rect x="104" y="230" width="432" height="10" fill="#3b8a6a" />
      <g fill="#eef7f2">{columns.map((x) => <path key={x} d={`M${x - 3} 230h18v5h-3v88h3v5h-18v-5h3v-88h-3z`} />)}</g>
      <path d="M302 328v-54a18 18 0 0 1 36 0v54z" fill="#08432d" />
      <rect x="84" y="328" width="472" height="11" fill="#eef7f2" />
      <rect x="66" y="339" width="508" height="11" fill="#d8ece2" />
      <rect x="48" y="350" width="544" height="11" fill="#bfe0d0" />
      <rect x="-1500" y="360" width="3640" height="12" fill="#06382a" />
    </svg>
  )
}
