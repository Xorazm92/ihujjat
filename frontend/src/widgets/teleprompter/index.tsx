/** To‘liq ekranli teleprompter: Bo‘sh joy — boshlash/to‘xtatish, ↑/↓ — tezlik, +/- — shrift, Esc — yopish. */
import { Pause, Play, RotateCcw, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { MasterVideoEpisode } from '@/entities/episode';
import { cn, useStoredState } from '@/shared/lib/utils';

export function Teleprompter({ episode, onClose }: { episode: MasterVideoEpisode; onClose: () => void }) {
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useStoredState('ih.prompter.speed', 2);
  const [size, setSize] = useStoredState('ih.prompter.size', 34);
  const [mirror, setMirror] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const carry = useRef(0);

  useEffect(() => {
    if (!playing) return;
    let frame = 0;
    let last = performance.now();
    const tick = (now: number) => {
      const el = box.current;
      if (el) {
        carry.current += ((now - last) / 1000) * speed * 28;
        const step = Math.floor(carry.current);
        if (step) { el.scrollTop += step; carry.current -= step; }
        if (el.scrollTop + el.clientHeight >= el.scrollHeight - 1) setPlaying(false);
      }
      last = now;
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      else if (e.key === ' ') { e.preventDefault(); setPlaying((p) => !p); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); setSpeed((s) => Math.min(6, s + 1)); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); setSpeed((s) => Math.max(1, s - 1)); }
      else if (e.key === '+' || e.key === '=') setSize((s) => Math.min(64, s + 4));
      else if (e.key === '-') setSize((s) => Math.max(20, s - 4));
    };
    window.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    return () => { window.removeEventListener('keydown', onKey); document.body.style.overflow = ''; };
  }, [onClose, setSpeed, setSize]);

  const ctrl = 'grid h-9 min-w-9 place-items-center rounded-lg px-2 text-sm text-white/70 hover:bg-white/10 hover:text-white';
  return createPortal(
    <div className="fixed inset-0 z-[70] flex flex-col bg-[#0a0a0b] text-white">
      <div className="flex flex-wrap items-center gap-2 border-b border-white/10 px-4 py-3">
        <span className="rounded-md bg-white/10 px-2 py-1 text-xs font-semibold">{episode.lessonNumber}-dars</span>
        <h2 className="mr-auto min-w-0 truncate text-sm text-white/80">{episode.title}</h2>
        <div className="flex items-center gap-1 rounded-xl bg-white/5 p-1">
          <button className={ctrl} onClick={() => setSize((s) => Math.max(20, s - 4))} aria-label="Shriftni kichraytirish">A−</button>
          <span className="w-10 text-center text-xs tabular-nums text-white/50">{size}</span>
          <button className={ctrl} onClick={() => setSize((s) => Math.min(64, s + 4))} aria-label="Shriftni kattalashtirish">A+</button>
        </div>
        <div className="flex items-center gap-0.5 rounded-xl bg-white/5 p-1" aria-label="Tezlik">
          {[1, 2, 3, 4, 5, 6].map((v) => (
            <button key={v} onClick={() => setSpeed(v)} className={cn(ctrl, 'min-w-8 text-xs', v === speed && 'bg-white text-black hover:bg-white hover:text-black')}>{v}</button>
          ))}
        </div>
        <button className={cn(ctrl, mirror && 'bg-white/15 text-white')} onClick={() => setMirror((m) => !m)}>Ko‘zgu</button>
        <button onClick={() => setPlaying((p) => !p)} className={cn('flex h-9 items-center gap-2 rounded-xl px-4 text-sm font-semibold', playing ? 'bg-amber-500 text-black' : 'bg-white text-black')}>
          {playing ? <Pause className="size-4" /> : <Play className="size-4" />}{playing ? 'Pauza' : 'Boshlash'}
        </button>
        <button className={ctrl} aria-label="Boshiga" onClick={() => { box.current?.scrollTo({ top: 0 }); setPlaying(false); }}><RotateCcw className="size-4" /></button>
        <button className={ctrl} aria-label="Yopish" onClick={onClose}><X className="size-5" /></button>
      </div>
      <div ref={box} className="relative flex-1 overflow-y-auto" style={{ transform: mirror ? 'scaleX(-1)' : undefined }}>
        <div className="pointer-events-none sticky top-[38%] z-10 h-0 border-t border-amber-400/40" />
        <div className="mx-auto max-w-4xl px-6 pb-[70vh] pt-[30vh] leading-[1.45]" style={{ fontSize: size }}>
          <p className="mb-2 text-[0.42em] font-semibold uppercase tracking-widest text-amber-400">0–15 soniya · xuk</p>
          <p className="mb-16 font-semibold">{episode.hook0to15s}</p>
          {episode.sections.map((s, i) => (
            <div key={i} className="mb-16">
              <p className="mb-2 text-[0.42em] font-semibold uppercase tracking-widest text-sky-400">{s.timestamp} · {s.headline}</p>
              <p className="text-white/95">{s.scriptOutline}</p>
              <p className="mt-3 text-[0.5em] text-white/40">🎬 {s.bRollVisuals}</p>
            </div>
          ))}
          <p className="mb-2 text-[0.42em] font-semibold uppercase tracking-widest text-emerald-400">CTA</p>
          <p className="font-semibold">«{episode.leadMagnet.callToAction}»</p>
        </div>
      </div>
      <div className="border-t border-white/10 px-4 py-2 text-center text-[11px] text-white/40">
        Bo‘sh joy — boshlash/pauza · ↑ ↓ — tezlik · + − — shrift · Esc — yopish
      </div>
    </div>,
    document.body,
  );
}
