// شعار إقامة: قوس نافذة دمشقية فوق عتبة
export const Logo = () => (
  <svg viewBox="0 0 32 32" aria-hidden="true">
    <path d="M7 28V14a9 9 0 0 1 18 0v14" fill="none" stroke="currentColor" strokeWidth="2.5" />
    <path d="M12 28v-9a4 4 0 0 1 8 0v9" fill="none" stroke="#A8823A" strokeWidth="2.5" />
    <path d="M4 28h24" stroke="currentColor" strokeWidth="2.5" />
  </svg>
);

// صورة بديلة عندما لا تُرفع صور للشقة: أقواس متكررة بلون يتغير حسب رقم الشقة
export function ArchPlaceholder({ seed = 1 }: { seed?: number }) {
  const tones = ["#2E5E4E", "#3F6F5E", "#5C7A6B", "#7C6A45", "#46625C", "#2F5160"];
  const c = tones[seed % tones.length];
  return (
    <svg viewBox="0 0 400 300" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" role="img" aria-label="">
      <rect width="400" height="300" fill="#E3EDE8" />
      {[0, 1, 2, 3].map((i) => (
        <path key={i} d={`M${30 + i * 92} 300V150a40 40 0 0 1 80 0v150`} fill={i % 2 ? "#F4F6F3" : c} opacity={i % 2 ? 1 : 0.9} />
      ))}
      <rect y="270" width="400" height="30" fill={c} opacity=".25" />
    </svg>
  );
}
