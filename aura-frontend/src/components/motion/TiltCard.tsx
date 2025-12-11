"use client";

import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import VanillaTilt from "vanilla-tilt";

export default function TiltCard({
  children,
  className,
  options,
}: {
  children: ReactNode;
  className?: string;
  options?: any;
}) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!ref.current) return;
    const node = ref.current as any;
    VanillaTilt.init(node, {
      max: 8,
      speed: 400,
      glare: true,
      "max-glare": 0.2,
      scale: 1.02,
      gyroscope: false,
      ...options,
    });
    return () => {
      try {
        node.vanillaTilt?.destroy?.();
      } catch {}
    };
  }, [options]);

  return (
    <div ref={ref} className={className}>
      {children}
    </div>
  );
}
