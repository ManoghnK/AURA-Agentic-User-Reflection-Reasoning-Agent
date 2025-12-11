"use client";

import { Canvas } from "@react-three/fiber";
import { Suspense } from "react";
import FloatingParticles from "@/components/three/FloatingParticles";

export default function BackgroundScene() {
  return (
    <div className="absolute inset-0 -z-10 pointer-events-none opacity-70">
      <Canvas
        dpr={[1, 2]}
        camera={{ position: [0, 0, 14], fov: 60 }}
        gl={{ antialias: true, powerPreference: "high-performance" }}
      >
        <Suspense fallback={null}>
          <ambientLight intensity={0.2} />
          {/* soft directional light for subtle depth */}
          <directionalLight position={[4, 6, 10]} intensity={0.4} />
          <FloatingParticles count={1400} />
        </Suspense>
      </Canvas>
    </div>
  );
}
