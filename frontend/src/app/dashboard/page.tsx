'use client';

import { useEffect, useState, useRef } from 'react';
import * as THREE from 'three';

// --- INLINE UI TELEMETRY CARDS ---
function LocalMetricTile({ title, value, status }: { title: string; value: string; status: string }) {
  return (
    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</p>
      <p className="text-2xl font-black text-slate-800 mt-2">{value}</p>
      <div className="mt-2 flex items-center gap-1.5">
        <span className={`h-2 w-2 rounded-full ${status === 'neutral' ? 'bg-slate-400' : 'bg-emerald-500'}`}></span>
        <span className="text-[11px] font-medium text-slate-500 capitalize">{status} link active</span>
      </div>
    </div>
  );
}

export default function InteractiveDashboard() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  
  const [speed, setSpeed] = useState(0);
  const [metrics, setMetrics] = useState({
    soc: 72.0,
    range_km: 226.8,
    odometer_km: 14230.0,
    health_score: 95.0
  });

  const keysRef = useRef({ w: false, s: false, a: false, d: false });

  useEffect(() => {
    // --- 1. WEBSOCKET DATALINK PIPELINE ---
    const ws = new WebSocket('ws://127.0.0.1:8000/ws/telemetry');
    socketRef.current = ws;
    ws.onmessage = (event) => {
      setMetrics(JSON.parse(event.data));
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      const key = e.key.toLowerCase();
      if (['w', 's', 'a', 'd'].includes(key)) keysRef.current[key as 'w'|'s'|'a'|'d'] = true;
    };
    const handleKeyUp = (e: KeyboardEvent) => {
      const key = e.key.toLowerCase();
      if (['w', 's', 'a', 'd'].includes(key)) keysRef.current[key as 'w'|'s'|'a'|'d'] = false;
    };
    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);

    // --- 2. ADVANCED THREE.JS ENVIRONMENT INITIALIZATION ---
    if (!containerRef.current) return;
    const width = containerRef.current.clientWidth;
    const height = 350;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#bae6fd'); // Sky Blue Daylight
    scene.fog = new THREE.FogExp2('#bae6fd', 0.008);

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    containerRef.current.appendChild(renderer.domElement);

    // Light Rigging
    const ambientLight = new THREE.AmbientLight('#ffffff', 0.65);
    scene.add(ambientLight);

    const dirLight = new THREE.DirectionalLight('#ffffff', 1.3);
    dirLight.position.set(0, 45, 20); // Center directional light to minimize off-balance shading look
    dirLight.castShadow = true;
    dirLight.shadow.mapSize.width = 2048;
    dirLight.shadow.mapSize.height = 2048;
    scene.add(dirLight);

    // --- 3. HIGH-FIDELITY BE.05 SUV CAR ASSEMBLY ---
    const carRoot = new THREE.Group();
    const carMeshGroup = new THREE.Group();

    const crimsonPaint = new THREE.MeshStandardMaterial({ color: '#be123c', metalness: 0.85, roughness: 0.15, envMapIntensity: 1.0 });
    const matteBlack = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.7 });
    const windowGlass = new THREE.MeshStandardMaterial({ color: '#090d16', roughness: 0.05, metalness: 0.95 });
    const darkChrome = new THREE.MeshStandardMaterial({ color: '#64748b', metalness: 0.8, roughness: 0.2 });

    // Main Body Panels Shell
    const lowerBody = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.45, 4.1), crimsonPaint);
    lowerBody.position.y = 0.55;
    lowerBody.castShadow = true;
    lowerBody.receiveShadow = true;
    carMeshGroup.add(lowerBody);

    // Front Sloped Nose
    const frontNose = new THREE.Mesh(new THREE.BoxGeometry(1.73, 0.22, 1.0), crimsonPaint);
    frontNose.position.set(0, 0.68, 1.55);
    carMeshGroup.add(frontNose);

    // Tapered Coupe Canopy Roof
    const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.42, 2.3), windowGlass);
    cabin.position.set(0, 0.96, -0.2);
    cabin.castShadow = true;
    carMeshGroup.add(cabin);

    const roofSkin = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.04, 1.6), crimsonPaint);
    roofSkin.position.set(0, 1.18, -0.2);
    carMeshGroup.add(roofSkin);

    // Angular Side Wheel Claddings
    const cladGeom = new THREE.BoxGeometry(0.08, 0.35, 0.9);
    const cladFL = new THREE.Mesh(cladGeom, matteBlack); cladFL.position.set(-0.89, 0.5, 1.25);
    const cladFR = cladFL.clone(); cladFR.position.x = 0.89;
    const cladRL = cladFL.clone(); cladRL.position.set(-0.89, 0.5, -1.25);
    const cladRR = cladFR.clone(); cladRR.position.set(0.91, 0.5, -1.25);
    carMeshGroup.add(cladFL, cladFR, cladRL, cladRR);

    // Tail Light Line
    const tailLight = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.05, 0.04), new THREE.MeshBasicMaterial({ color: '#ff1e56' }));
    tailLight.position.set(0, 0.68, -2.06);
    carMeshGroup.add(tailLight);

    // Wheels
    const tireGeom = new THREE.CylinderGeometry(0.42, 0.42, 0.3, 32);
    const rimGeom = new THREE.CylinderGeometry(0.28, 0.28, 0.31, 16);
    const wheels: THREE.Group[] = [];
    const wheelOffsets = [[-0.85, 0.42, 1.25], [0.85, 0.42, 1.25], [-0.85, 0.42, -1.25], [0.85, 0.42, -1.25]];

    wheelOffsets.forEach((pos) => {
      const wGroup = new THREE.Group();
      const tire = new THREE.Mesh(tireGeom, matteBlack); tire.rotation.z = Math.PI / 2; tire.castShadow = true;
      const rim = new THREE.Mesh(rimGeom, darkChrome); rim.rotation.z = Math.PI / 2;
      wGroup.add(tire, rim);
      wGroup.position.set(pos[0], pos[1], pos[2]);
      wheels.push(wGroup);
      carMeshGroup.add(wGroup);
    });

    carRoot.add(carMeshGroup);
    scene.add(carRoot);

    // --- 4. ENVIRONMENT AND ROADWAY MATRIX ---
    const road = new THREE.Mesh(
      new THREE.PlaneGeometry(16, 1000),
      new THREE.MeshStandardMaterial({ color: '#4b5563', roughness: 0.7 }) 
    );
    road.rotation.x = -Math.PI / 2;
    road.receiveShadow = true;
    scene.add(road);

    // Curbs
    const curbL = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 1000), new THREE.MeshStandardMaterial({ color: '#9ca3af' }));
    curbL.rotation.x = -Math.PI / 2; curbL.position.set(-8.3, 0.01, 0);
    const curbR = curbL.clone(); curbR.position.x = 8.3;
    scene.add(curbL, curbR);

    // Moving Road Dashes
    const dashes = new THREE.Group();
    for (let i = 0; i < 40; i++) {
      const dash = new THREE.Mesh(new THREE.PlaneGeometry(0.25, 6), new THREE.MeshBasicMaterial({ color: '#ffffff' }));
      dash.rotation.x = -Math.PI / 2;
      dash.position.set(0, 0.02, -i * 30);
      dashes.add(dash);
    }
    scene.add(dashes);

    // Scenery Poles
    const poleGroup = new THREE.Group();
    for (let i = 0; i < 20; i++) {
      const pole = new THREE.Group();
      const vertical = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 7), darkChrome); vertical.position.y = 3.5;
      const arm = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.1, 0.1), darkChrome); arm.position.set(0.65, 7, 0);
      pole.add(vertical, arm);
      pole.position.set(-9.0, 0, -i * 50);
      poleGroup.add(pole);
    }
    scene.add(poleGroup);

    // --- 5. FIXED: PERFECT BACKSIDE CHASE ANGLE CALIBRATION ---
    // Positioned dead center (x=0), elevated to look slightly down onto the roof (y=2.5), pushed right behind the chassis (z=5.8)
    camera.position.set(0, 2.5, 5.8);

    // --- 6. REAL-TIME ENGINE TICK LOOP ---
    let currentSpeed = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      const dt = clock.getDelta();

      if (keysRef.current.w) currentSpeed = Math.min(currentSpeed + 35 * dt, 140);
      else if (keysRef.current.s) currentSpeed = Math.max(currentSpeed - 60 * dt, -20);
      else currentSpeed -= currentSpeed * 2.0 * dt;

      // Handle lane position changes smoothly
      if (keysRef.current.a) {
        carRoot.position.x = Math.max(carRoot.position.x - 6.0 * dt, -4.5);
        carMeshGroup.rotation.y = THREE.MathUtils.lerp(carMeshGroup.rotation.y, 0.08, 0.1);
      } else if (keysRef.current.d) {
        carRoot.position.x = Math.min(carRoot.position.x + 6.0 * dt, 4.5);
        carMeshGroup.rotation.y = THREE.MathUtils.lerp(carMeshGroup.rotation.y, -0.08, 0.1);
      } else {
        carMeshGroup.rotation.y = THREE.MathUtils.lerp(carMeshGroup.rotation.y, 0, 0.15);
      }

      setSpeed(Math.abs(currentSpeed));
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ speed: Math.abs(currentSpeed) }));
      }

      // Track speed loop scrolling animations
      dashes.position.z += currentSpeed * 0.35 * dt;
      if (dashes.position.z > 30) dashes.position.z = 0;

      poleGroup.position.z += currentSpeed * 0.35 * dt;
      if (poleGroup.position.z > 50) poleGroup.position.z = 0;

      // Spin tire wheels
      wheels.forEach(w => w.rotation.x += (currentSpeed * 0.15) * dt);

      // FIXED: Lock camera x position exactly onto carRoot position to track it dead-center from behind
      camera.position.x = carRoot.position.x;
      camera.lookAt(new THREE.Vector3(carRoot.position.x, 0.8, carRoot.position.z - 4.0));

      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    };

    animate();

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
      ws.close();
      if (containerRef.current) containerRef.current.innerHTML = '';
    };
  }, []);

  return (
    <div className="p-6 space-y-6 bg-slate-50 min-h-screen grid grid-cols-1 xl:grid-cols-3 gap-6">
      <div className="xl:col-span-2 space-y-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex justify-between items-center mb-3">
            <h2 className="text-lg font-bold text-slate-800">AEGIS Live 3D Digital Twin SUV Cockpit View</h2>
            <div className="flex gap-4 text-xs font-semibold text-slate-500">
              <span>⌨️ Active controls: <kbd className="bg-slate-100 px-1 rounded">W</kbd> <kbd className="bg-slate-100 px-1 rounded">A</kbd> <kbd className="bg-slate-100 px-1 rounded">S</kbd> <kbd className="bg-slate-100 px-1 rounded">D</kbd></span>
            </div>
          </div>
          <div ref={containerRef} className="w-full overflow-hidden rounded-lg shadow-inner border border-slate-300 bg-sky-200" style={{ height: '350px' }} />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <LocalMetricTile title="Live State of Charge" value={`${metrics.soc}%`} status="normal" />
          <LocalMetricTile title="Autonomy Range Remaining" value={`${metrics.range_km} km`} status="normal" />
          <LocalMetricTile title="Odometer Matrix Log" value={`${metrics.odometer_km} km`} status="neutral" />
        </div>
      </div>
      <div className="space-y-4">
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm text-center">
          <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wide">Digital Speedometer</h3>
          <p className="text-6xl font-black text-slate-800 mt-4 tracking-tight">{Math.round(speed)}</p>
          <p className="text-xs font-bold text-sky-500 tracking-widest uppercase mt-1">KM/H Velocity</p>
        </div>
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h3 className="text-sm font-bold text-slate-700 mb-3">Kalman Filter Diagnostics</h3>
          <div className="flex flex-col items-center justify-center py-4">
            <div className="relative flex items-center justify-center rounded-full border-8 border-sky-500/20 h-28 w-28">
              <span className="text-2xl font-black text-slate-800">{metrics.health_score}%</span>
            </div>
            <p className="text-[11px] font-medium text-slate-400 mt-3 text-center">Structural SOH Index Status</p>
          </div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <h3 className="text-sm font-bold text-slate-700 mb-2">Active ECU System Logs</h3>
          <div className="p-2.5 rounded-lg bg-sky-50 border border-sky-100 text-xs">
            <p className="font-semibold text-sky-900">Backside Chase Camera Active</p>
            <p className="text-[10px] text-sky-600 mt-0.5">Streaming real-time vehicular control profiles down the WebSocket state manager pipelines.</p>
          </div>
        </div>
      </div>
    </div>
  );
}