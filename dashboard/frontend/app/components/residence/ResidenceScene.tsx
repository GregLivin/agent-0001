"use client";

import { useEffect, useRef } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import {
  CapsuleCollider,
  Physics,
  RigidBody,
} from "@react-three/rapier";
import type { RapierRigidBody } from "@react-three/rapier";
import * as THREE from "three";

type V3 = [number, number, number];

function SolidBox({
  position,
  size,
  color,
  rotation = [0, 0, 0],
}: {
  position: V3;
  size: V3;
  color: string;
  rotation?: V3;
}) {
  return (
    <RigidBody type="fixed" colliders="cuboid" position={position} rotation={rotation}>
      <mesh castShadow receiveShadow>
        <boxGeometry args={size} />
        <meshStandardMaterial color={color} roughness={0.72} />
      </mesh>
    </RigidBody>
  );
}

function RoomFloor({ position, size, color = "#b6a58d" }: {
  position: V3; size: V3; color?: string;
}) {
  return <SolidBox position={position} size={size} color={color} />;
}

function Car({ position, color, accent }: {
  position: V3; color: string; accent: string;
}) {
  return (
    <group position={position}>
      <SolidBox position={[0, 0.65, 0]} size={[2.5, 0.75, 4.8]} color={color} />
      <SolidBox position={[0, 1.28, -0.25]} size={[1.9, 0.75, 2.35]} color={accent} />
      {[-1, 1].map((x) =>
        [-1.5, 1.5].map((z) => (
          <mesh key={`${x}-${z}`} position={[x * 1.18, 0.42, z]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.39, 0.39, 0.2, 20]} />
            <meshStandardMaterial color="#17191d" roughness={0.9} />
          </mesh>
        ))
      )}
      <mesh position={[0, 0.68, 2.42]}>
        <boxGeometry args={[1.6, 0.18, 0.06]} />
        <meshStandardMaterial color="#e8e0ca" emissive="#e8e0ca" emissiveIntensity={0.35} />
      </mesh>
    </group>
  );
}

function Garage() {
  return (
    <group>
      <RoomFloor position={[23, -0.2, 0]} size={[12, 0.4, 14]} color="#777b80" />
      <SolidBox position={[29, 2.2, 0]} size={[0.35, 4.4, 14]} color="#77716b" />
      <SolidBox position={[23, 2.2, -7]} size={[12, 4.4, 0.35]} color="#77716b" />
      <SolidBox position={[17, 2.2, -5.8]} size={[0.35, 4.4, 2.4]} color="#77716b" />
      <SolidBox position={[17, 2.2, 5.8]} size={[0.35, 4.4, 2.4]} color="#77716b" />
      <SolidBox position={[23, 4.4, 0]} size={[12, 0.35, 14]} color="#514c47" />
      <Car position={[20, 0, -3.6]} color="#172b40" accent="#9bb2c7" />
      <Car position={[26, 0, -3.6]} color="#a8a9a7" accent="#d9dedc" />
      <Car position={[23, 0, 2]} color="#442b27" accent="#a78c78" />
    </group>
  );
}

function ResidenceBuilding() {
  return (
    <group>
      {/* Ground floor */}
      <RoomFloor position={[0, -0.2, 0]} size={[34, 0.4, 26]} />

      {/* Ground-floor perimeter, with an entrance and garage passage */}
      <SolidBox position={[-17, 2.2, 0]} size={[0.4, 4.4, 26]} color="#d4c7b4" />
      <SolidBox position={[0, 2.2, -13]} size={[34, 4.4, 0.4]} color="#d4c7b4" />
      <SolidBox position={[-11, 2.2, 13]} size={[12, 4.4, 0.4]} color="#d4c7b4" />
      <SolidBox position={[11, 2.2, 13]} size={[12, 4.4, 0.4]} color="#d4c7b4" />
      <SolidBox position={[17, 2.2, -9]} size={[0.4, 4.4, 8]} color="#d4c7b4" />
      <SolidBox position={[17, 2.2, 9]} size={[0.4, 4.4, 8]} color="#d4c7b4" />

      {/* Panoramic ocean-facing windows */}
      <SolidBox position={[-8, 2.3, -12.72]} size={[0.12, 3.8, 0.12]} color="#8aa7b5" />
      <SolidBox position={[0, 2.3, -12.72]} size={[0.12, 3.8, 0.12]} color="#8aa7b5" />
      <SolidBox position={[8, 2.3, -12.72]} size={[0.12, 3.8, 0.12]} color="#8aa7b5" />

      {/* Second floor, with an opening for the staircase */}
      <RoomFloor position={[-15, 4.1, 0]} size={[4, 0.4, 26]} color="#d0c2ad" />
      <RoomFloor position={[5, 4.1, 0]} size={[24, 0.4, 26]} color="#d0c2ad" />
      <RoomFloor position={[-10, 4.1, -8]} size={[6, 0.4, 10]} color="#d0c2ad" />
      <RoomFloor position={[-10, 4.1, 10]} size={[6, 0.4, 6]} color="#d0c2ad" />

      {/* Upper-floor perimeter */}
      <SolidBox position={[-17, 6.3, 0]} size={[0.4, 4.4, 26]} color="#d4c7b4" />
      <SolidBox position={[17, 6.3, 0]} size={[0.4, 4.4, 26]} color="#d4c7b4" />
      <SolidBox position={[0, 6.3, -13]} size={[34, 4.4, 0.4]} color="#d4c7b4" />
      <SolidBox position={[0, 6.3, 13]} size={[34, 4.4, 0.4]} color="#d4c7b4" />

      {/* Stair ramp connecting the two levels */}
      <SolidBox
        position={[-10, 2.05, 2]}
        size={[3.2, 0.35, 10.8]}
        color="#80634b"
        rotation={[0.37, 0, 0]}
      />

      {/* Main-floor room dividers */}
      <SolidBox position={[-5, 2, -5]} size={[0.2, 4, 8]} color="#b7a58d" />
      <SolidBox position={[7, 2, 5]} size={[0.2, 4, 8]} color="#b7a58d" />

      {/* Upper-floor room dividers */}
      <SolidBox position={[5, 6.2, -4]} size={[0.2, 4, 9]} color="#b7a58d" />
      <SolidBox position={[5, 6.2, 6]} size={[12, 4, 0.2]} color="#b7a58d" />

      {/* Ground floor: entrance console, living room, fireplace */}
      <SolidBox position={[-12, 0.65, 9]} size={[3.5, 1.3, 0.8]} color="#604733" />
      <SolidBox position={[5, 0.6, -5]} size={[7, 1.1, 2]} color="#c2b5a4" />
      <SolidBox position={[5, 1.8, -6]} size={[7, 1.8, 0.3]} color="#e4dfd4" />
      <SolidBox position={[9, 1.4, -12]} size={[4, 2.5, 0.3]} color="#302e2c" />

      {/* Dining table and chairs */}
      <SolidBox position={[-10, 0.9, -3]} size={[5, 0.2, 3]} color="#60452f" />
      {[-11.5, -8.5].map((x) =>
        [-4.2, -1.8].map((z) => (
          <SolidBox key={`${x}-${z}`} position={[x, 0.45, z]} size={[0.8, 0.9, 0.8]} color="#574333" />
        ))
      )}

      {/* Kitchen island and counters */}
      <SolidBox position={[-10, 0.85, -9]} size={[7, 1.7, 1.5]} color="#8c7967" />
      <SolidBox position={[-14.5, 1.3, -6]} size={[1.2, 2.6, 5]} color="#c9c5bb" />

      {/* Executive office */}
      <SolidBox position={[-11, 0.85, 5]} size={[5, 0.25, 2.2]} color="#503925" />
      <SolidBox position={[-11, 1.65, 4.2]} size={[1.1, 1.1, 0.12]} color="#101e2b" />
      <SolidBox position={[-11, 1.65, 5]} size={[1.1, 1.1, 0.12]} color="#101e2b" />
      <SolidBox position={[-11, 1.65, 5.8]} size={[1.1, 1.1, 0.12]} color="#101e2b" />

      {/* Conference room */}
      <SolidBox position={[10, 0.9, 8]} size={[7, 0.25, 3]} color="#503925" />
      {[-2.5, 0, 2.5].map((x) =>
        [-2, 2].map((z) => (
          <SolidBox key={`${x}-${z}`} position={[10 + x, 0.5, 8 + z]} size={[0.8, 1, 0.8]} color="#343c45" />
        ))
      )}

      {/* Upper floor: master bedroom and bed */}
      <SolidBox position={[10, 4.85, -8]} size={[6, 0.7, 4]} color="#66503e" />
      <SolidBox position={[10, 5.35, -8.7]} size={[5.8, 0.35, 3]} color="#e4ddd0" />

      {/* Private lounge */}
      <SolidBox position={[10, 4.8, 3]} size={[6, 0.8, 1.8]} color="#a99b89" />

      {/* Library shelves */}
      <SolidBox position={[-10, 5.6, -10]} size={[3, 3, 0.7]} color="#503925" />
      <SolidBox position={[-10, 6.6, -9.55]} size={[2.8, 0.12, 0.6]} color="#a17b52" />

      {/* Fitness equipment */}
      <SolidBox position={[11, 4.85, 10]} size={[3, 0.25, 1]} color="#343c45" />
      <SolidBox position={[13, 5.5, 10]} size={[0.25, 1.3, 0.25]} color="#343c45" />

      {/* Upper-floor storage */}
      <SolidBox position={[-13, 5.1, 9]} size={[2.5, 1.8, 2]} color="#826c58" />

      {/* Attached garage and luxury collection */}
      <Garage />

      {/* Ocean and outdoor terrace */}
      <mesh position={[0, -0.8, -32]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[100, 50]} />
        <meshStandardMaterial color="#23617d" roughness={0.28} metalness={0.2} />
      </mesh>
      <RoomFloor position={[0, -0.12, -16]} size={[28, 0.24, 6]} color="#b59a79" />
      <SolidBox position={[-10, 0.65, -16]} size={[3, 1.3, 1]} color="#b5a18a" />
      <SolidBox position={[10, 0.65, -16]} size={[3, 1.3, 1]} color="#b5a18a" />
    </group>
  );
}

function Character() {
  const body = useRef<RapierRigidBody>(null);
  const keys = useRef<Record<string, boolean>>({});
  const yaw = useRef(0);
  const pitch = useRef(0.22);
  const jumpLatch = useRef(false);

  const characterPosition = useRef(new THREE.Vector3(0, 1.2, 8));
  const characterVerticalVelocity = useRef(0);

  const { camera, gl } = useThree();

  useEffect(() => {
    const down = (event: KeyboardEvent) => {
      keys.current[event.code] = true;

      if (
        ["Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(event.code)
      ) {
        event.preventDefault();
      }
    };

    const up = (event: KeyboardEvent) => {
      keys.current[event.code] = false;
    };

    const click = () => {
      if (document.pointerLockElement !== gl.domElement) {
        void gl.domElement.requestPointerLock();
      }
    };

    const mouse = (event: MouseEvent) => {
      if (document.pointerLockElement !== gl.domElement) return;

      yaw.current -= event.movementX * 0.0025;

      pitch.current = THREE.MathUtils.clamp(
        pitch.current + event.movementY * 0.0018,
        -0.1,
        0.75
      );
    };

    gl.domElement.addEventListener("click", click);
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    document.addEventListener("mousemove", mouse);

    return () => {
      gl.domElement.removeEventListener("click", click);
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      document.removeEventListener("mousemove", mouse);
    };
  }, [gl]);

  // Run character controls before Rapier begins its physics step.
  // This keeps rigid-body mutations outside the Rust world-step callback.
  useFrame((_, delta) => {
    if (!body.current) return;

    const currentPosition = characterPosition.current;
    const currentVerticalVelocity = characterVerticalVelocity.current;

    const forward =
      Number(!!(keys.current.KeyW || keys.current.ArrowUp)) -
      Number(!!(keys.current.KeyS || keys.current.ArrowDown));

    const sideways =
      Number(!!(keys.current.KeyD || keys.current.ArrowRight)) -
      Number(!!(keys.current.KeyA || keys.current.ArrowLeft));

    const direction = new THREE.Vector3(
      -Math.sin(yaw.current) * forward +
        Math.cos(yaw.current) * sideways,
      0,
      -Math.cos(yaw.current) * forward -
        Math.sin(yaw.current) * sideways
    );

    if (direction.lengthSq() > 0) direction.normalize();

    const speed =
      keys.current.ShiftLeft || keys.current.ShiftRight ? 8 : 4.5;

    const grounded =
      currentPosition.y < 1.35 ||
      (currentPosition.y > 4.7 && currentPosition.y < 5.45);

    let verticalVelocity = currentVerticalVelocity;

    if (keys.current.Space && !jumpLatch.current && grounded) {
      verticalVelocity = 6.5;
      jumpLatch.current = true;
    }

    if (!keys.current.Space) {
      jumpLatch.current = false;
    }

    body.current.setLinvel(
      {
        x: direction.x * speed,
        y: verticalVelocity,
        z: direction.z * speed,
      },
      true
    );

    if (direction.lengthSq() > 0.01) {
      const rotation = new THREE.Quaternion().setFromAxisAngle(
        new THREE.Vector3(0, 1, 0),
        Math.atan2(direction.x, direction.z) + Math.PI
      );

      body.current.setRotation(rotation, true);
    }

    // Read the previous completed physics state for the camera.
    const position = body.current.translation();
    const velocity = body.current.linvel();

    characterPosition.current.set(
      position.x,
      position.y,
      position.z
    );

    characterVerticalVelocity.current = velocity.y;

    const target = new THREE.Vector3(
      position.x + Math.sin(yaw.current) * 7,
      position.y + 2.5 + pitch.current * 2,
      position.z + Math.cos(yaw.current) * 7
    );

    camera.position.lerp(target, 1 - Math.exp(-6 * delta));

    camera.lookAt(
      position.x,
      position.y + 0.6,
      position.z
    );
  }, -1);
  return (
    <RigidBody
      ref={body}
      colliders={false}
      position={[0, 1.2, 8]}
      enabledRotations={[false, false, false]}
      linearDamping={2}
      mass={1}
    >
      <CapsuleCollider args={[0.55, 0.35]} />

      <group>
        <mesh position={[0, 0.1, 0]} castShadow>
          <capsuleGeometry args={[0.34, 0.75, 6, 12]} />
          <meshStandardMaterial color="#182b40" roughness={0.6} />
        </mesh>

        <mesh position={[0, 0.78, 0]} castShadow>
          <sphereGeometry args={[0.25, 24, 24]} />
          <meshStandardMaterial color="#c99e7b" roughness={0.7} />
        </mesh>

        <mesh position={[0, 0.8, -0.22]}>
          <boxGeometry args={[0.32, 0.08, 0.08]} />
          <meshStandardMaterial color="#20252c" />
        </mesh>
      </group>
    </RigidBody>
  );
}
export default function ResidenceScene() {
  return (
    <div style={{ height: "min(78vh, 850px)", minHeight: 580, width: "100%", position: "relative" }}>
      <Canvas
        shadows
        dpr={[1, 1.5]}
        camera={{ position: [0, 5, 16], fov: 65, near: 0.1, far: 180 }}
        gl={{ antialias: true }}
      >
        <color attach="background" args={["#9dbacb"]} />
        <fog attach="fog" args={["#9dbacb", 55, 110]} />
        <ambientLight intensity={1.1} />
        <directionalLight position={[15, 24, 12]} intensity={2.1} castShadow />
        <hemisphereLight args={["#d9efff", "#76614c", 0.8]} />
        <Physics gravity={[0, -9.81, 0]}>
          <ResidenceBuilding />
          <Character />
        </Physics>
      </Canvas>

      <div style={{
        position: "absolute", left: 16, bottom: 16, padding: "12px 16px",
        background: "#101722dd", color: "#fff", border: "1px solid #657789",
        borderRadius: 12, fontSize: 12, lineHeight: 1.8, pointerEvents: "none"
      }}>
        <strong>AGENT-0001 RESIDENCE</strong><br />
        WASD / Arrows Â· Move &nbsp; Shift Â· Run<br />
        Space Â· Jump &nbsp; Mouse Â· Look around<br />
        Click the world to capture the mouse Â· Esc to release
      </div>
    </div>
  );
}
