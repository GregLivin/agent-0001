"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";

function OfficeRoom() {
  return (
    <group>
      {/* Ocean beyond panoramic windows */}
      <mesh position={[0, 4, -14]}>
        <planeGeometry args={[60, 25]} />
        <meshBasicMaterial color="#174c70" />
      </mesh>

      {/* Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[24, 20]} />
        <meshStandardMaterial color="#88847d" roughness={0.28} />
      </mesh>

      {/* Side walls */}
      {[-12, 12].map((x) => (
        <mesh key={x} position={[x, 5, 0]}>
          <boxGeometry args={[0.35, 10, 20]} />
          <meshStandardMaterial color="#303641" />
        </mesh>
      ))}

      {/* Window frames and panoramic glass */}
      {[-8, 0, 8].map((x) => (
        <group key={x} position={[x, 4.8, -9.8]}>
          <mesh>
            <boxGeometry args={[7.7, 7.5, 0.15]} />
            <meshPhysicalMaterial
              color="#6ba5bd"
              transparent
              opacity={0.3}
              roughness={0.12}
              metalness={0.2}
            />
          </mesh>
          <mesh>
            <boxGeometry args={[0.12, 7.7, 0.25]} />
            <meshStandardMaterial color="#282c33" />
          </mesh>
        </group>
      ))}

      {/* Ceiling and rear architectural frame */}
      <mesh position={[0, 9.8, -10]}>
        <boxGeometry args={[24, 0.4, 0.5]} />
        <meshStandardMaterial color="#292d35" />
      </mesh>

      {/* Executive desk */}
      <group position={[0, 0, -2.5]}>
        <mesh position={[0, 1.5, 0]}>
          <boxGeometry args={[6, 0.3, 2.5]} />
          <meshStandardMaterial color="#62452f" roughness={0.25} />
        </mesh>

        {[-2.4, 2.4].map((x) => (
          <mesh key={x} position={[x, 0.7, 0]}>
            <boxGeometry args={[0.3, 1.4, 2]} />
            <meshStandardMaterial color="#252a30" />
          </mesh>
        ))}

        {[-1.8, 0, 1.8].map((x) => (
          <group key={x} position={[x, 2.25, -0.7]}>
            <mesh>
              <boxGeometry args={[1.5, 0.95, 0.1]} />
              <meshStandardMaterial
                color="#081725"
                emissive="#15557c"
                emissiveIntensity={0.8}
              />
            </mesh>
            <mesh position={[0, -0.6, 0]}>
              <boxGeometry args={[0.12, 0.3, 0.12]} />
              <meshStandardMaterial color="#858585" />
            </mesh>
          </group>
        ))}
      </group>

      {/* Bookshelf */}
      <group position={[-9, 0, -6]}>
        <mesh position={[0, 2.6, 0]}>
          <boxGeometry args={[3.2, 5.2, 1]} />
          <meshStandardMaterial color="#493326" />
        </mesh>

        {[0.7, 1.8, 2.9, 4].map((y) => (
          <mesh key={y} position={[0, y, 0.55]}>
            <boxGeometry args={[3.1, 0.12, 0.9]} />
            <meshStandardMaterial color="#98704c" />
          </mesh>
        ))}

        {Array.from({ length: 16 }).map((_, i) => (
          <mesh
            key={i}
            position={[
              -1.2 + (i % 8) * 0.34,
              1.25 + Math.floor(i / 8) * 1.1,
              0.2
            ]}
          >
            <boxGeometry args={[0.24, 0.8, 0.35]} />
            <meshStandardMaterial
              color={["#9b593f", "#c1a16d", "#526c78", "#7c8060"][i % 4]}
            />
          </mesh>
        ))}
      </group>

      {/* Lounge */}
      <group position={[7, 0, -4]}>
        <mesh position={[0, 0.85, 0]}>
          <boxGeometry args={[4.5, 0.9, 1.8]} />
          <meshStandardMaterial color="#b7afa2" />
        </mesh>
        <mesh position={[0, 1.5, -0.7]}>
          <boxGeometry args={[4.5, 1.2, 0.35]} />
          <meshStandardMaterial color="#b7afa2" />
        </mesh>
        <mesh position={[0, 0.45, 2.2]}>
          <boxGeometry args={[3, 0.12, 1.5]} />
          <meshStandardMaterial color="#573e2c" />
        </mesh>
      </group>

      {/* Agent-0001 placeholder */}
      <group position={[0, 0, 1]}>
        <mesh position={[0, 1.25, 0]}>
          <capsuleGeometry args={[0.38, 1.1, 8, 16]} />
          <meshStandardMaterial color="#172333" />
        </mesh>
        <mesh position={[0, 2.15, 0]}>
          <sphereGeometry args={[0.31, 32, 32]} />
          <meshStandardMaterial color="#c69b78" />
        </mesh>
      </group>

      {/* Lighting */}
      <ambientLight intensity={1.1} />
      <directionalLight position={[5, 12, 8]} intensity={2} />
      <pointLight position={[0, 7, 0]} intensity={1.5} color="#f5d6a0" />
      <pointLight position={[-8, 5, -3]} intensity={0.8} color="#e8b77c" />
      <pointLight position={[8, 5, -2]} intensity={0.8} color="#b7d8ee" />
    </group>
  );
}

export default function OfficeScene() {
  return (
    <div style={{ width: "100%", height: "75vh", minHeight: "620px" }}>
      <Canvas
        shadows
        camera={{ position: [13, 10, 17], fov: 43, near: 0.1, far: 150 }}
      >
        <color attach="background" args={["#182330"]} />
        <OfficeRoom />
        <OrbitControls
          target={[0, 2.5, -1]}
          enableDamping
          dampingFactor={0.06}
          minDistance={7}
          maxDistance={35}
          maxPolarAngle={Math.PI / 2.05}
        />
      </Canvas>
    </div>
  );
}
