/**
 * Harakat primitivlari: scroll-reveal, 3D egilish (tilt), raqam animatsiyasi. Reduced-motion hurmat qilinadi.
 *
 * Yengil rejim: butun ilova `m` komponentlaridan foydalanadi (`motion` nomi bilan eksport qilinadi), animatsiya
 * imkoniyatlari (`domMax` — layoutId bilan) esa alohida bo‘lakda asinxron yuklanadi (MotionProvider).
 * `motion/react` ni to‘g‘ridan-to‘g‘ri import QILMANG — faqat shu moduldan.
 */
import {
  animate, AnimatePresence, LazyMotion, m, useInView, useMotionValue, useReducedMotion, useSpring, useTransform,
} from 'motion/react';
import { type PointerEvent, type ReactNode, useEffect, useRef, useState } from 'react';
import { cn, formatNumber } from '../lib/utils';

export { AnimatePresence, m as motion, useMotionValue, useReducedMotion, useSpring, useTransform };

const loadFeatures = () => import('./motion-features').then((mod) => mod.default);

/** Ilova ildizida bir marta. strict: tasodifan og‘ir `motion` komponenti ishlatilsa — xato. */
export function MotionProvider({ children }: { children: ReactNode }) {
  return <LazyMotion features={loadFeatures} strict>{children}</LazyMotion>;
}

export const spring = { type: 'spring', stiffness: 260, damping: 26 } as const;

/** Ekranga kirganda yumshoq paydo bo‘lish. `delay` — ketma-ket ko‘rsatish uchun. */
export function Reveal({ children, delay = 0, y = 18, className }: { children: ReactNode; delay?: number; y?: number; className?: string }) {
  const reduce = useReducedMotion();
  return (
    <m.div className={className}
      initial={reduce ? false : { opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.55, delay, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </m.div>
  );
}

/** Sichqoncha ortidan 3D egiladigan quti (kartochkalar uchun). */
type TiltProps = { children: ReactNode; className?: string; max?: number; scale?: number; glare?: boolean };

/** Sichqoncha (hover) bor qurilmalarda — sensorli ekranda effekt ko‘rinmaydi, shuning uchun hisoblanmaydi ham. */
const canHover = typeof matchMedia !== 'undefined' && matchMedia('(hover: hover) and (pointer: fine)').matches;

/** 3D egilish (faqat hover qurilmalarda). Sensorli ekranlarda oddiy konteyner — mobil asosiy oqim yengil. */
export function Tilt(props: TiltProps) {
  return canHover ? <TiltEffect {...props} /> : <div className={props.className}>{props.children}</div>;
}

function TiltEffect({ children, className, max = 10, scale = 1.02, glare = true }: TiltProps) {
  const reduce = useReducedMotion();
  const px = useMotionValue(0.5);
  const py = useMotionValue(0.5);
  const sx = useSpring(px, { stiffness: 220, damping: 20 });
  const sy = useSpring(py, { stiffness: 220, damping: 20 });
  const rotateY = useTransform(sx, [0, 1], [-max, max]);
  const rotateX = useTransform(sy, [0, 1], [max, -max]);
  const glareBg = useTransform([sx, sy] as never, ([x, y]: number[]) =>
    `radial-gradient(circle at ${x * 100}% ${y * 100}%, rgb(255 255 255 / .35), transparent 55%)`);
  const [hover, setHover] = useState(false);

  const move = (e: PointerEvent<HTMLDivElement>) => {
    if (reduce || e.pointerType === 'touch') return;
    const r = e.currentTarget.getBoundingClientRect();
    px.set((e.clientX - r.left) / r.width);
    py.set((e.clientY - r.top) / r.height);
  };
  const leave = () => { px.set(0.5); py.set(0.5); setHover(false); };

  return (
    <div style={{ perspective: 900 }} className={className}>
      <m.div onPointerMove={move} onPointerEnter={() => setHover(true)} onPointerLeave={leave}
        style={reduce ? undefined : { rotateX, rotateY, transformStyle: 'preserve-3d' }}
        animate={{ scale: hover && !reduce ? scale : 1 }} transition={spring} className="relative h-full">
        {children}
        {glare && !reduce && (
          <m.div aria-hidden className="pointer-events-none absolute inset-0 rounded-[inherit] mix-blend-soft-light"
            style={{ background: glareBg, opacity: hover ? 1 : 0 }} />
        )}
      </m.div>
    </div>
  );
}

/** Raqamni 0 dan sanab ko‘rsatish. */
export function CountUp({ value, className }: { value: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useReducedMotion();
  useEffect(() => {
    if (!inView || !ref.current) return;
    if (reduce) { ref.current.textContent = formatNumber(value); return; }
    const controls = animate(0, value, { duration: 1.2, ease: 'easeOut', onUpdate: (v) => { if (ref.current) ref.current.textContent = formatNumber(Math.round(v)); } });
    return () => controls.stop();
  }, [inView, value, reduce]);
  return <span ref={ref} className={cn('tabular-nums', className)}>0</span>;
}
