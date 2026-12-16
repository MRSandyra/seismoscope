import {
  Component,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
  type ComponentRef,
} from "react";
import { Canvas, type ThreeEvent } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import type { Event } from "../../api/client";
import {
  depthColor,
  globe,
  inverse,
  markerRadius,
  resample,
  transect,
  type Point,
} from "../../geometry/earth";

type Props = {
  events: Event[];
  allEvents?: Event[];
  playing?: boolean;
  selected: string | null;
  select: (id: string) => void;
  lines: Point[][];
  a: Point;
  b: Point;
  width: number;
  pick: (p: Point) => void;
  pickMode: string | null;
  depth?: boolean;
  exaggeration: number;
};
class Boundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
function available() {
  try {
    const c = document.createElement("canvas");
    const gl = c.getContext("webgl2");
    gl?.getExtension("WEBGL_lose_context")?.loseContext();
    return !!gl;
  } catch {
    return false;
  }
}
function Coast({ lines }: { lines: Point[][] }) {
  const geometry = useMemo(() => {
    const coords: number[] = [];
    for (const line of lines) {
      const points = resample(line);
      for (let i = 0; i < points.length - 1; i++) {
        coords.push(...globe(points[i], 1.002), ...globe(points[i + 1], 1.002));
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(coords, 3));
    return g;
  }, [lines]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <lineSegments geometry={geometry}>
      <lineBasicMaterial color="#6a98a4" transparent opacity={0.85} />
    </lineSegments>
  );
}
function Grid() {
  const geometry = useMemo(() => {
    const points: number[] = [];
    for (let lat = -60; lat <= 60; lat += 30)
      for (let lon = -180; lon < 180; lon += 3)
        points.push(
          ...globe([lon, lat], 1.001),
          ...globe([lon + 3, lat], 1.001),
        );
    for (let lon = -180; lon < 180; lon += 30)
      for (let lat = -90; lat < 90; lat += 3)
        points.push(
          ...globe([lon, lat], 1.001),
          ...globe([lon, lat + 3], 1.001),
        );
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
    return g;
  }, []);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <lineSegments geometry={geometry}>
      <lineBasicMaterial color="#294555" />
    </lineSegments>
  );
}
function Markers(p: Props) {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const source = p.allEvents ?? p.events;
  const positions = useMemo(
    () =>
      source.map((e) => {
        if (p.depth) {
          const t = transect(p.a, p.b, [e.longitude, e.latitude]);
          return [
            t.along / 100,
            (-(e.depth_km ?? 0) / 100) * p.exaggeration,
            t.cross / 100,
          ] as [number, number, number];
        }
        return globe([e.longitude, e.latitude], 1.005);
      }),
    [source, p.depth, p.a, p.b, p.exaggeration],
  );
  useLayoutEffect(() => {
    if (!mesh.current) return;
    const obj = new THREE.Object3D();
    const color = new THREE.Color();
    source.forEach((e, i) => {
      obj.position.set(...positions[i]);
      obj.scale.setScalar(p.depth ? 0.045 : markerRadius(e.magnitude));
      obj.updateMatrix();
      mesh.current!.setMatrixAt(i, obj.matrix);
      mesh.current!.setColorAt(i, color.set(depthColor(e.depth_km)));
    });
    mesh.current.count = source.length;
    mesh.current.instanceMatrix.needsUpdate = true;
    if (mesh.current.instanceColor)
      mesh.current.instanceColor.needsUpdate = true;
    mesh.current.computeBoundingSphere();
  }, [source, p.depth, positions]);
  useLayoutEffect(() => {
    if (mesh.current) mesh.current.count = p.events.length;
  }, [p.events.length, source, positions]);
  const i = p.events.findIndex((e) => e.event_id === p.selected);
  return (
    <>
      <instancedMesh
        ref={mesh}
        args={[undefined, undefined, 5000]}
        onClick={(e: ThreeEvent<MouseEvent>) => {
          e.stopPropagation();
          const id = e.instanceId;
          if (id !== undefined) p.select(p.events[id].event_id);
        }}
      >
        <sphereGeometry args={[1, 6, 4]} />
        <meshBasicMaterial />
      </instancedMesh>
      {i >= 0 && (
        <mesh position={positions[i]}>
          <sphereGeometry
            args={[
              p.depth ? 0.09 : markerRadius(p.events[i].magnitude) * 1.9,
              16,
              12,
            ]}
          />
          <meshBasicMaterial color="#ffffff" wireframe />
        </mesh>
      )}
    </>
  );
}
export function Map2D(p: Props) {
  const xy = ([lon, lat]: Point) => [
    24 + ((lon - 94) / 48) * 852,
    24 + ((7 - lat) / 19) * 337,
  ];
  const [ax, ay] = xy(p.a),
    [bx, by] = xy(p.b);
  return (
    <div className="map-wrap">
      <svg
        viewBox="0 0 900 385"
        role="img"
        aria-label="Peta koordinat Indonesia dan sekitarnya"
        onClick={(e) => {
          if (!p.pickMode) return;
          const svg = e.currentTarget,
            matrix = svg.getScreenCTM();
          if (!matrix) return;
          const point = svg.createSVGPoint();
          point.x = e.clientX;
          point.y = e.clientY;
          const local = point.matrixTransform(matrix.inverse());
          p.pick([
            94 + ((local.x - 24) / 852) * 48,
            7 - ((local.y - 24) / 337) * 19,
          ]);
        }}
      >
        <defs>
          <clipPath id="study">
            <rect x="24" y="24" width="852" height="337" />
          </clipPath>
        </defs>
        <g clipPath="url(#study)">
          {p.lines.map((line, i) => (
            <polyline
              key={i}
              points={line.map((v) => xy(v).join(",")).join(" ")}
              fill="none"
              stroke="#638590"
              strokeWidth="1.4"
            />
          ))}
          <line
            x1={ax}
            y1={ay}
            x2={bx}
            y2={by}
            stroke="#EDF3F8"
            strokeDasharray="7 5"
          />
          <text x={ax} y={ay - 10} fill="white">
            A
          </text>
          <text x={bx} y={by - 10} fill="white">
            B
          </text>
          {p.events.map((e) => {
            const [x, y] = xy([e.longitude, e.latitude]);
            return (
              <circle
                key={e.event_id}
                cx={x}
                cy={y}
                r={e.event_id === p.selected ? 8 : 5}
                fill={depthColor(e.depth_km)}
                stroke={e.event_id === p.selected ? "white" : "#0b1420"}
                strokeWidth="2"
                onClick={(ev) => {
                  ev.stopPropagation();
                  if (p.pickMode) p.pick([e.longitude, e.latitude]);
                  else p.select(e.event_id);
                }}
              >
                <title>{`${e.event_id} · M${e.magnitude ?? "?"} · ${e.depth_km ?? "?"} km`}</title>
              </circle>
            );
          })}
        </g>
        <text x="24" y="377" fill="#AABAC8" fontSize="12">
          94°E
        </text>
        <text x="830" y="377" fill="#AABAC8" fontSize="12">
          142°E
        </text>
      </svg>
      <p className="map-caption">
        Peta koordinat untuk eksplorasi · garis pantai Natural Earth 1:110m
      </p>
    </div>
  );
}
export default function Visualization(p: Props) {
  const [webgl] = useState(available);
  const [failed, setFailed] = useState(false);
  const controls = useRef<ComponentRef<typeof OrbitControls>>(null);
  const fallback = (
    <>
      <p className="notice">
        WebGL tidak tersedia. Peta 2D dan daftar tetap dapat digunakan.
      </p>
      <Map2D {...p} />
    </>
  );
  if (!webgl || failed) return fallback;
  const center = transect(p.a, p.b, p.b).length / 200;
  return (
    <Boundary fallback={fallback}>
      <div className="canvas-wrap">
        <Canvas
          role="img"
          camera={{
            position: p.depth ? [center, 3.5, 9] : globe([118, -4], 2.65),
            fov: 44,
            near: 0.001,
            far: 100,
          }}
          dpr={[1, 1.5]}
          frameloop={p.playing ? "always" : "demand"}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener(
              "webglcontextlost",
              (e) => {
                e.preventDefault();
                setFailed(true);
              },
              { once: true },
            );
          }}
          aria-label={p.depth ? "Volume kedalaman 3D" : "Globe 3D interaktif"}
        >
          {p.depth ? (
            <>
              <gridHelper args={[30, 30, "#456271", "#203b4c"]} />
              <mesh rotation={[-Math.PI / 2, 0, 0]} position={[center, 0, 0]}>
                <planeGeometry args={[center * 2 + 1, p.width / 50]} />
                <meshBasicMaterial
                  color="#2EC4B6"
                  transparent
                  opacity={0.1}
                  side={THREE.DoubleSide}
                />
              </mesh>
              <axesHelper args={[2]} />
            </>
          ) : (
            <>
              <mesh
                onClick={(e) => {
                  if (p.pickMode) {
                    e.stopPropagation();
                    p.pick(inverse([e.point.x, e.point.y, e.point.z]));
                  }
                }}
              >
                <sphereGeometry args={[1, 64, 48]} />
                <meshBasicMaterial color="#122e40" />
              </mesh>
              <Grid />
              <Coast lines={p.lines} />
            </>
          )}
          <Markers {...p} />
          <OrbitControls
            ref={controls}
            makeDefault
            target={p.depth ? [center, -1, 0] : [0, 0, 0]}
            enablePan={!!p.depth}
            minDistance={p.depth ? 1 : 1.15}
            maxDistance={p.depth ? 40 : 5}
          />
        </Canvas>
        <button
          className="camera-reset"
          onClick={() => {
            const c = controls.current;
            if (c) {
              c.object.position.set(
                ...(p.depth
                  ? ([center, 3.5, 9] as [number, number, number])
                  : globe([118, -4], 2.65)),
              );
              c.target.set(
                ...(p.depth
                  ? ([center, -1, 0] as [number, number, number])
                  : ([0, 0, 0] as [number, number, number])),
              );
              c.update();
            }
          }}
        >
          Fokus wilayah
        </button>
        {p.depth && (
          <div className="volume-label">
            x: sepanjang · z: samping · y: −kedalaman
            <br />
            Unit 100 km · vertikal ×{p.exaggeration} · bidang 0 km
          </div>
        )}
      </div>
    </Boundary>
  );
}
