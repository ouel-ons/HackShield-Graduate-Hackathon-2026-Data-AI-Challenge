
export function Radar() {
  return (
    <div
      aria-hidden="true"
      className="relative flex h-64 w-64 shrink-0
                 items-center justify-center"
    >
      <div className="absolute inset-0 rounded-full
                      bg-indigo-500/10 blur-3xl" />

      {[64, 112, 160, 208, 256].map((size) => (
        <div
          key={size}
          className="absolute rounded-full
                     border border-indigo-400/15"
          style={{
            width: size,
            height: size,
          }}
        />
      ))}

      <div className="absolute h-full w-px bg-indigo-400/10" />
      <div className="absolute h-px w-full bg-indigo-400/10" />

      <div className="radar-sweep absolute inset-0 rounded-full"
           style={{
             background:
               "conic-gradient(from 0deg, transparent 75%, #818cf840)",
           }}
      />

      <div className="absolute left-[25%] top-[30%]
                      h-2 w-2 rounded-full bg-indigo-300
                      shadow-[0_0_12px_#818cf8]" />

      <div className="absolute right-[23%] top-[42%]
                      h-2 w-2 rounded-full bg-indigo-300
                      shadow-[0_0_12px_#818cf8]" />

      <div className="absolute bottom-[22%] left-[42%]
                      h-1.5 w-1.5 rounded-full bg-indigo-400" />

      <div className="signal-pulse h-5 w-5 rounded-full
                      border border-indigo-300 bg-indigo-400/40
                      shadow-[0_0_30px_#818cf8]" />
    </div>
  );
}
