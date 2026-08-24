import { useEffect, useRef } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { Edges, GizmoHelper, GizmoViewport, Grid, Html, Line, OrbitControls, TransformControls } from "@react-three/drei";
import * as THREE from "three";
import type { Operation, Part, Project } from "../api/types";
import { api } from "../api/client";
import { run, useApp } from "../state/store";

const DEG = Math.PI / 180;

function partColor(project: Project, part: Part, selected: boolean) {
  if (selected) return "#22c55e";
  if (part.color_override) return part.color_override;
  const mat = project.materials.find((m) => m.id === part.material_id);
  return mat?.color || "#d6d3d1";
}

function explodedOffset(part: Part, exploded: boolean): [number, number, number] {
  if (!exploded) return [0, 0, 0];
  return [part.transform.x * 0.18, part.transform.y * 0.18, part.transform.z * 0.18];
}

function MachiningMarks({ part }: { part: Part }) {
  const selectedOp = useApp((s) => s.selectedOpId);
  return (
    <group>
      {part.operations.filter((o) => o.visible).map((op) => (
        <OpMark key={op.id} part={part} op={op} selected={selectedOp === op.id} />
      ))}
    </group>
  );
}

function OpMark({ part, op, selected }: { part: Part; op: Operation; selected: boolean }) {
  const { length: L, width: W, thickness: T } = part.geometry;
  const x = op.x - L / 2;
  const y = op.y - W / 2;
  const zFace = op.face === "B" ? -T / 2 : T / 2;
  const color = selected ? "#f59e0b" : op.type === "GROOVE" ? "#38bdf8" : "#ef4444";
  if (op.type === "HOLE" || op.type === "EDGE_HOLE") {
    const r = Math.max((op.diameter || 5) / 2, 1);
    return (
      <mesh
        position={[x, y, zFace - Math.sign(zFace || 1) * (op.depth / 2)]}
        rotation={[Math.PI / 2, 0, 0]}
        onClick={(e) => {
          e.stopPropagation();
          useApp.getState().select([part.id]);
          useApp.getState().selectOp(op.id);
        }}
      >
        <cylinderGeometry args={[r, r, op.depth || 1, 16]} />
        <meshStandardMaterial color={color} />
      </mesh>
    );
  }
  const w = op.width || 8;
  const len = op.length || 40;
  return (
    <mesh
      position={[x + len / 2, y, zFace]}
      onClick={(e) => {
        e.stopPropagation();
        useApp.getState().select([part.id]);
        useApp.getState().selectOp(op.id);
      }}
    >
      <boxGeometry args={[len, w, 2]} />
      <meshStandardMaterial color={color} />
    </mesh>
  );
}

function EdgeBands({ part }: { part: Part }) {
  const { length: L, width: W, thickness: T } = part.geometry;
  const t = Math.max(T, 4);
  const segs: { pos: [number, number, number]; size: [number, number, number]; on: boolean }[] = [
    { pos: [0, W / 2, 0], size: [L, 2, t], on: !!part.edges.top.material_id },
    { pos: [0, -W / 2, 0], size: [L, 2, t], on: !!part.edges.bottom.material_id },
    { pos: [-L / 2, 0, 0], size: [2, W, t], on: !!part.edges.left.material_id },
    { pos: [L / 2, 0, 0], size: [2, W, t], on: !!part.edges.right.material_id },
  ];
  return (
    <group>
      {segs.map((s, i) =>
        s.on ? (
          <mesh key={i} position={s.pos}>
            <boxGeometry args={s.size} />
            <meshStandardMaterial color="#f59e0b" />
          </mesh>
        ) : null
      )}
    </group>
  );
}

function FaceLabels({ part }: { part: Part }) {
  const z = part.geometry.thickness / 2 + 8;
  return (
    <group>
      <Html position={[0, 0, z]} center style={{ fontSize: 11, color: "#22c55e", pointerEvents: "none" }}>
        Face A
      </Html>
      <Html position={[0, 0, -z]} center style={{ fontSize: 11, color: "#38bdf8", pointerEvents: "none" }}>
        Face B
      </Html>
    </group>
  );
}

function PartMesh({ part, project }: { part: Part; project: Project }) {
  const selectedIds = useApp((s) => s.selectedIds);
  const isolate = useApp((s) => s.isolate);
  const transparent = useApp((s) => s.transparent);
  const exploded = useApp((s) => s.exploded);
  const showEdges = useApp((s) => s.showEdges);
  const showMachining = useApp((s) => s.showMachining);
  const showFaceAB = useApp((s) => s.showFaceAB);
  const showBBox = useApp((s) => s.showBBox);
  const measuring = useApp((s) => s.measuring);
  const showDims = useApp((s) => s.showDims);
  const selected = selectedIds.includes(part.id);
  if (!part.visibility) return null;
  if (isolate && selectedIds.length && !selected) return null;
  const [ex, ey, ez] = explodedOffset(part, exploded);
  const { x, y, z, rx, ry, rz } = part.transform;
  const g = part.geometry;
  const color = partColor(project, part, selected);
  return (
    <group position={[x + ex, y + ey, z + ez]} rotation={[rx * DEG, ry * DEG, rz * DEG]}>
      <mesh
        userData={{ partId: part.id }}
        onClick={(e) => {
          e.stopPropagation();
          if (measuring) {
            const p = e.point;
            const pts = [...useApp.getState().measurePts, [p.x, p.y, p.z] as [number, number, number]];
            const last = pts.slice(-2);
            let dist: number | null = null;
            if (last.length === 2) {
              const a = last[0], b = last[1];
              dist = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
            }
            useApp.setState({ measurePts: pts.slice(-2), measureDist: dist });
            return;
          }
          useApp.getState().select([part.id], e.ctrlKey || e.metaKey);
        }}
      >
        <boxGeometry args={[g.length, g.width, g.thickness]} />
        <meshStandardMaterial
          color={color}
          transparent={transparent && !selected}
          opacity={transparent && !selected ? 0.28 : 1}
          roughness={0.55}
          metalness={0.05}
        />
        {selected && <Edges color="#22c55e" />}
      </mesh>
      {showBBox && selected && (
        <mesh>
          <boxGeometry args={[g.length + 2, g.width + 2, g.thickness + 2]} />
          <meshBasicMaterial color="#22c55e" wireframe />
        </mesh>
      )}
      {showEdges && <EdgeBands part={part} />}
      {showMachining && <MachiningMarks part={part} />}
      {showFaceAB && selected && <FaceLabels part={part} />}
      {showDims && selected && (
        <Html position={[0, g.width / 2 + 20, 0]} center style={{ pointerEvents: "none", fontFamily: "Fira Code", fontSize: 11, color: "#f8fafc" }}>
          {g.length.toFixed(0)} × {g.width.toFixed(0)} × {g.thickness.toFixed(0)} mm
        </Html>
      )}
    </group>
  );
}

function Manipulators({ project }: { project: Project }) {
  const selectedIds = useApp((s) => s.selectedIds);
  const mode = useApp((s) => s.mode);
  const id = selectedIds[0];
  const part = project.parts.find((p) => p.id === id);
  const gref = useRef<THREE.Group>(null);
  if (!part || part.locked || mode !== "design") return null;
  return (
    <TransformControls
      mode="translate"
      onMouseUp={() => {
        const p = gref.current?.position;
        if (!p) return;
        void run(() =>
          api.patchPart(project.id, part.id, {
            transform: { ...part.transform, x: p.x, y: p.y, z: p.z },
          })
        );
      }}
    >
      <group ref={gref} position={[part.transform.x, part.transform.y, part.transform.z]} />
    </TransformControls>
  );
}

function zu(x: number, y: number, z: number) {
  return new THREE.Vector3(x, z, -y);
}

function CameraRig() {
  const view = useApp((s) => s.cameraView);
  const nonce = useApp((s) => s.cameraNonce);
  const ortho = useApp((s) => s.ortho);
  const selectedIds = useApp((s) => s.selectedIds);
  const project = useApp((s) => s.project);
  const { camera, size } = useThree();
  const controls = useThree((s) => s.controls) as { target: THREE.Vector3; update: () => void } | null;

  useEffect(() => {
    let tx = 400, ty = 200, tz = 900;
    if (selectedIds[0] && project) {
      const p = project.parts.find((x) => x.id === selectedIds[0]);
      if (p) {
        tx = p.transform.x;
        ty = p.transform.y;
        tz = p.transform.z;
      }
    }
    const offsets: Record<string, [number, number, number]> = {
      iso: [tx + 1000, ty - 2000, tz + 300],
      front: [tx, ty - 1800, tz],
      back: [tx, ty + 1800, tz],
      left: [tx - 1800, ty, tz],
      right: [tx + 1800, ty, tz],
      top: [tx, ty, tz + 2200],
      bottom: [tx, ty, tz - 2200],
      reset: [1400, -1800, 1200],
    };
    const [cx, cy, cz] = offsets[view] || offsets.iso;
    camera.up.set(0, 1, 0);
    camera.position.copy(zu(cx, cy, cz));
    const target = view === "reset" ? zu(400, 200, 900) : zu(tx, ty, tz);
    if (camera instanceof THREE.OrthographicCamera) {
      camera.left = -size.width;
      camera.right = size.width;
      camera.top = size.height;
      camera.bottom = -size.height;
      camera.zoom = 0.45;
      camera.updateProjectionMatrix();
    }
    if (controls) {
      controls.target.copy(target);
      controls.update();
    } else {
      camera.lookAt(target);
    }
    camera.updateProjectionMatrix();
  }, [view, nonce, ortho, camera, controls, selectedIds, project, size]);
  return null;
}

function Scene() {
  const project = useApp((s) => s.project);
  const showGrid = useApp((s) => s.showGrid);
  const showAxes = useApp((s) => s.showAxes);
  const showHardware = useApp((s) => s.showHardware);
  if (!project) return null;
  return (
    <>
      <ambientLight intensity={0.7} />
      <directionalLight position={[800, 1800, 900]} intensity={1.15} />
      <directionalLight position={[-600, 400, -400]} intensity={0.35} />
      {showGrid && (
        <Grid
          args={[4000, 4000]}
          cellSize={50}
          sectionSize={200}
          cellColor="#1e293b"
          sectionColor="#334155"
          fadeDistance={8000}
          infiniteGrid
        />
      )}
      <group rotation={[-Math.PI / 2, 0, 0]}>
        {showAxes && <axesHelper args={[400]} />}
        {project.parts.map((part) => (
          <PartMesh key={part.id} part={part} project={project} />
        ))}
        {showHardware &&
          project.hardware.map((h) =>
            h.part_ids.slice(0, 1).map((pid) => {
              const part = project.parts.find((p) => p.id === pid);
              if (!part) return null;
              return (
                <Html key={h.id} position={[part.transform.x, part.transform.y, part.transform.z + 40]} center style={{ fontSize: 10, color: "#94a3b8" }}>
                  {h.name} ×{h.quantity}
                </Html>
              );
            })
          )}
        <Manipulators project={project} />
        <MeasureLine />
      </group>
    </>
  );
}

function MeasureLine() {
  const pts = useApp((s) => s.measurePts);
  const dist = useApp((s) => s.measureDist);
  if (pts.length < 2) return null;
  const mid = [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2, (pts[0][2] + pts[1][2]) / 2] as const;
  return (
    <>
      <Line points={pts} color="#f8fafc" lineWidth={2} />
      <Html position={mid} center style={{ fontFamily: "Fira Code", fontSize: 12, color: "#22c55e" }}>
        {dist?.toFixed(1)} mm
      </Html>
    </>
  );
}

export function Viewport() {
  const ortho = useApp((s) => s.ortho);
  const cameraView = useApp((s) => s.cameraView);
  const setView = (v: typeof cameraView) => useApp.setState({ cameraView: v, cameraNonce: useApp.getState().cameraNonce + 1 });
  return (
    <div className="viewport">
      <div className="overlay-tools">
        {(["iso", "front", "back", "left", "right", "top", "bottom"] as const).map((v) => (
          <button key={v} className={cameraView === v ? "active" : ""} onClick={() => setView(v)}>
            {v}
          </button>
        ))}
        <button onClick={() => setView("reset")}>reset</button>
        <button onClick={() => useApp.setState({ ortho: !useApp.getState().ortho })}>
          {ortho ? "ortho" : "persp"}
        </button>
        <button onClick={() => setView(cameraView)}>fit</button>
      </div>
      <Canvas
        key={ortho ? "o" : "p"}
        orthographic={ortho}
        camera={
          ortho
            ? { position: [1400, 1200, 1800], up: [0, 1, 0], near: -5000, far: 20000, zoom: 0.35 }
            : { position: [1400, 1200, 1800], fov: 40, near: 1, far: 30000, up: [0, 1, 0] }
        }
        onPointerMissed={() => useApp.getState().select([])}
      >
        <color attach="background" args={["#070b16"]} />
        <OrbitControls makeDefault enableDamping dampingFactor={0.12} />
        <CameraRig />
        <Scene />
        <GizmoHelper alignment="bottom-right" margin={[48, 48]}>
          <GizmoViewport axisColors={["#ef4444", "#22c55e", "#38bdf8"]} labelColor="white" />
        </GizmoHelper>
      </Canvas>
    </div>
  );
}
