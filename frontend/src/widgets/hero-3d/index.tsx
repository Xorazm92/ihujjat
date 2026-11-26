/** CSS 3D sahna: perspektivadagi hujjatlar to‘plami, muhr, tangalar. Sichqoncha bilan parallaks. */
import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from '@/shared/ui/motion';
import { Check, Coins, FileDown, Stamp } from 'lucide-react';
import { type PointerEvent, type ReactNode } from 'react';

function Sheet({ z, rotate, x, y, tone, children, delay }: {
  z: number; rotate: number; x: number; y: number; tone: string; children?: ReactNode; delay: number;
}) {
  return (
    <motion.div className="absolute left-1/2 top-1/2 h-[340px] w-[250px] rounded-[10px] shadow-paper preserve-3d"
      style={{ x: x - 125, y: y - 170, rotateZ: rotate, translateZ: z, background: tone }}
      initial={{ opacity: 0, translateZ: z - 160, rotateX: 30 }}
      animate={{ opacity: 1, translateZ: z, rotateX: 0 }}
      transition={{ duration: 1, delay, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </motion.div>
  );
}

function Lines({ n, dark }: { n: number; dark?: boolean }) {
  return (
    <div className="space-y-[7px]">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className={dark ? 'h-[4px] rounded-full bg-neutral-200' : 'h-[4px] rounded-full bg-black/10'}
          style={{ width: `${62 + ((i * 53) % 36)}%` }} />
      ))}
    </div>
  );
}

export function Hero3D() {
  const reduce = useReducedMotion();
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const sx = useSpring(mx, { stiffness: 90, damping: 18 });
  const sy = useSpring(my, { stiffness: 90, damping: 18 });
  const rotY = useTransform(sx, [-1, 1], [-14, 18]);
  const rotX = useTransform(sy, [-1, 1], [16, -6]);
  const coinX = useTransform(sx, [-1, 1], [-24, 24]);
  const coinY = useTransform(sy, [-1, 1], [-18, 18]);

  const move = (e: PointerEvent<HTMLDivElement>) => {
    if (reduce) return;
    const r = e.currentTarget.getBoundingClientRect();
    mx.set(((e.clientX - r.left) / r.width) * 2 - 1);
    my.set(((e.clientY - r.top) / r.height) * 2 - 1);
  };

  return (
    <div className="relative h-[440px] w-full select-none sm:h-[480px]" style={{ perspective: 1200 }}
      onPointerMove={move} onPointerLeave={() => { mx.set(0); my.set(0); }} aria-hidden>
      {/* fon doiralari */}
      <div className="absolute left-1/2 top-1/2 size-[420px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand/15 blur-2xl" />
      <div className="spin-slow absolute left-1/2 top-1/2 size-[400px] -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-dashed border-brand/25" />

      <motion.div className="absolute inset-0 preserve-3d" style={reduce ? { rotateX: 8, rotateY: -6 } : { rotateX: rotX, rotateY: rotY }}>
        <div className="float absolute inset-0 preserve-3d">
          <Sheet z={-90} rotate={-14} x={-70} y={20} tone="var(--sec-personnel)" delay={0.05}>
            <div className="p-6 pt-10"><Lines n={12} /></div>
          </Sheet>
          <Sheet z={-40} rotate={11} x={80} y={-6} tone="var(--sec-applications)" delay={0.15}>
            <div className="p-6 pt-10"><Lines n={12} /></div>
          </Sheet>
          <Sheet z={30} rotate={-3} x={0} y={0} tone="#ffffff" delay={0.3}>
            <div className="flex h-full flex-col p-7">
              <p className="text-center font-serif text-[15px] font-bold tracking-[0.3em] text-neutral-900">ШАРТНОМА</p>
              <p className="mt-1 text-center font-serif text-[10px] text-neutral-500">ижарага бериш тўғрисида</p>
              <div className="mt-2 flex justify-between font-serif text-[9px] text-neutral-500"><span>Тошкент ш.</span><span>№ 01/2026</span></div>
              <div className="mt-4"><Lines n={6} dark /></div>
              <div className="mt-3 rounded-md bg-[#fdebe3] px-2 py-1.5 text-[10px] font-semibold text-[#c4441f]">«NAVRO‘Z OBOD» MChJ · STIR 302145879</div>
              <div className="mt-3"><Lines n={4} dark /></div>
              <div className="mt-auto flex items-end justify-between">
                <div className="w-20 border-t border-neutral-400 pt-1 text-[8px] text-neutral-400">imzo</div>
                <div className="grid size-16 rotate-[-14deg] place-items-center rounded-full border-[3px] border-[#0f5c5a]/70 text-[#0f5c5a]/80">
                  <Stamp className="size-6" />
                </div>
              </div>
            </div>
          </Sheet>
        </div>

        {/* uchib yuruvchi elementlar */}
        <motion.div className="absolute right-[12%] top-[8%] preserve-3d" style={{ x: coinX, y: coinY, translateZ: 140 }}>
          <div className="float grid size-16 place-items-center rounded-full bg-gradient-to-br from-[#ffd46b] to-[#d89611] text-white shadow-lift ring-4 ring-white/60" style={{ animationDelay: '-2s' }}>
            <Coins className="size-7" />
          </div>
        </motion.div>
        <motion.div className="absolute bottom-[10%] left-[8%] preserve-3d" style={{ x: coinY, y: coinX, translateZ: 120 }}>
          <div className="float flex items-center gap-2 rounded-2xl bg-surface px-4 py-3 text-sm font-semibold text-ink shadow-lift" style={{ animationDelay: '-4s' }}>
            <span className="grid size-8 place-items-center rounded-full bg-ok text-white"><Check className="size-4" /></span>
            24/24 maydon
          </div>
        </motion.div>
        <motion.div className="absolute bottom-[20%] right-[9%] preserve-3d" style={{ x: coinX, translateZ: 180 }}>
          <div className="float flex items-center gap-2 rounded-full bg-deep px-4 py-2.5 text-sm font-semibold text-white shadow-lift dark:text-[#0d1f1e]" style={{ animationDelay: '-1s' }}>
            <FileDown className="size-4" />Word tayyor
          </div>
        </motion.div>
      </motion.div>
    </div>
  );
}
