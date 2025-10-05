import React, { useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, AlertTriangle, CheckCircle, Clock, MapPin } from 'lucide-react';

const UAVDeconflictionSystem = () => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [selectedScenario, setSelectedScenario] = useState('conflict');
  const [deconflictionResult, setDeconflictionResult] = useState(null);
  const [simulationSpeed] = useState(50);

  // Primary drone mission
  const primaryMission = {
    waypoints: [
      { x: 50, y: 50, z: 100 },
      { x: 150, y: 100, z: 120 },
      { x: 250, y: 150, z: 100 },
      { x: 350, y: 100, z: 110 },
      { x: 450, y: 50, z: 100 }
    ],
    timeWindow: { start: 0, end: 100 },
    speed: 5
  };

  // Simulated drones
  const scenarios = {
    conflict: [
      {
        id: 'DRONE-001',
        waypoints: [
          { x: 100, y: 200, z: 105 },
          { x: 200, y: 150, z: 115 },
          { x: 300, y: 100, z: 105 }
        ],
        timeWindow: { start: 20, end: 60 },
        speed: 4,
        color: '#ef4444'
      },
      {
        id: 'DRONE-002',
        waypoints: [
          { x: 400, y: 150, z: 108 },
          { x: 350, y: 100, z: 112 },
          { x: 300, y: 50, z: 108 }
        ],
        timeWindow: { start: 40, end: 80 },
        speed: 3.5,
        color: '#f59e0b'
      }
    ],
    safe: [
      {
        id: 'DRONE-003',
        waypoints: [
          { x: 100, y: 300, z: 150 },
          { x: 200, y: 350, z: 160 },
          { x: 300, y: 300, z: 150 }
        ],
        timeWindow: { start: 0, end: 50 },
        speed: 4,
        color: '#10b981'
      },
      {
        id: 'DRONE-004',
        waypoints: [
          { x: 400, y: 250, z: 80 },
          { x: 300, y: 280, z: 85 },
          { x: 200, y: 250, z: 80 }
        ],
        timeWindow: { start: 60, end: 100 },
        speed: 3,
        color: '#3b82f6'
      }
    ]
  };

  const SAFETY_BUFFER = 50;

  const interpolatePosition = (waypoints, progress, speed) => {
    if (waypoints.length < 2) return waypoints[0];

    const totalDistance = waypoints.reduce((acc, wp, i) => {
      if (i === 0) return 0;
      const prev = waypoints[i - 1];
      return acc + Math.sqrt(
        Math.pow(wp.x - prev.x, 2) +
        Math.pow(wp.y - prev.y, 2) +
        Math.pow(wp.z - prev.z, 2)
      );
    }, 0);

    const targetDistance = (progress / 100) * totalDistance;
    let accDistance = 0;

    for (let i = 1; i < waypoints.length; i++) {
      const prev = waypoints[i - 1];
      const curr = waypoints[i];
      const segmentDist = Math.sqrt(
        Math.pow(curr.x - prev.x, 2) +
        Math.pow(curr.y - prev.y, 2) +
        Math.pow(curr.z - prev.z, 2)
      );

      if (accDistance + segmentDist >= targetDistance) {
        const t = (targetDistance - accDistance) / segmentDist;
        return {
          x: prev.x + (curr.x - prev.x) * t,
          y: prev.y + (curr.y - prev.y) * t,
          z: prev.z + (curr.z - prev.z) * t
        };
      }
      accDistance += segmentDist;
    }

    return waypoints[waypoints.length - 1];
  };

  const checkDeconfliction = () => {
    const conflicts = [];
    const otherDrones = scenarios[selectedScenario];

    for (let t = 0; t <= 100; t += 2) {
      const primaryPos = interpolatePosition(
        primaryMission.waypoints,
        t,
        primaryMission.speed
      );

      otherDrones.forEach(drone => {
        if (t >= drone.timeWindow.start && t <= drone.timeWindow.end) {
          const droneProgress = ((t - drone.timeWindow.start) /
            (drone.timeWindow.end - drone.timeWindow.start)) * 100;
          const dronePos = interpolatePosition(
            drone.waypoints,
            droneProgress,
            drone.speed
          );

          const distance = Math.sqrt(
            Math.pow(primaryPos.x - dronePos.x, 2) +
            Math.pow(primaryPos.y - dronePos.y, 2) +
            Math.pow(primaryPos.z - dronePos.z, 2)
          );

          if (distance < SAFETY_BUFFER) {
            conflicts.push({
              time: t,
              droneId: drone.id,
              location: primaryPos,
              distance: distance.toFixed(2),
              altitude: primaryPos.z.toFixed(1)
            });
          }
        }
      });
    }

    return {
      status: conflicts.length > 0 ? 'CONFLICT' : 'CLEAR',
      conflicts: conflicts.slice(0, 5),
      totalConflicts: conflicts.length
    };
  };

  useEffect(() => {
    const result = checkDeconfliction();
    setDeconflictionResult(result);
  }, [selectedScenario]);

  useEffect(() => {
    let interval;
    if (isPlaying) {
      interval = setInterval(() => {
        setCurrentTime(prev => {
          if (prev >= 100) {
            setIsPlaying(false);
            return 100;
          }
          return prev + 1;
        });
      }, simulationSpeed);
    }
    return () => clearInterval(interval);
  }, [isPlaying, simulationSpeed]);

  const reset = () => {
    setCurrentTime(0);
    setIsPlaying(false);
  };

  const primaryPos = interpolatePosition(primaryMission.waypoints, currentTime, primaryMission.speed);
  const otherDrones = scenarios[selectedScenario];

  return (
    <div className="w-full h-screen bg-gradient-to-br from-slate-900 to-slate-800 text-white p-6">
      <div className="max-w-7xl mx-auto h-full flex flex-col">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-3xl font-bold mb-2">UAV Strategic Deconfliction System</h1>
          <p className="text-slate-300">4D Spatiotemporal Conflict Detection & Resolution</p>
        </div>

        {/* Main Content */}
        <div className="flex-1 grid grid-cols-3 gap-6 min-h-0">
          {/* Visualization Panel */}
          <div className="col-span-2 bg-slate-800 rounded-lg p-4 flex flex-col">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold">3D Airspace Visualization</h2>
              <div className="flex gap-2">
                <button
                  onClick={() => setSelectedScenario('conflict')}
                  className={`px-3 py-1 rounded ${
                    selectedScenario === 'conflict' 
                      ? 'bg-red-600' 
                      : 'bg-slate-700 hover:bg-slate-600'
                  }`}
                >
                  Conflict Scenario
                </button>
                <button
                  onClick={() => setSelectedScenario('safe')}
                  className={`px-3 py-1 rounded ${
                    selectedScenario === 'safe' 
                      ? 'bg-green-600' 
                      : 'bg-slate-700 hover:bg-slate-600'
                  }`}
                >
                  Safe Scenario
                </button>
              </div>
            </div>

            {/* 2D Top View */}
            <div className="flex-1 bg-slate-900 rounded relative overflow-hidden">
              <svg width="100%" height="100%" viewBox="0 0 500 400" className="absolute inset-0">
                {/* Grid */}
                <defs>
                  <pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse">
                    <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#334155" strokeWidth="0.5"/>
                  </pattern>
                </defs>
                <rect width="500" height="400" fill="url(#grid)" />

                {/* Primary mission path */}
                <path
                  d={`M ${primaryMission.waypoints.map(wp => `${wp.x},${wp.y}`).join(' L ')}`}
                  stroke="#3b82f6"
                  strokeWidth="2"
                  fill="none"
                  strokeDasharray="5,5"
                />
                {primaryMission.waypoints.map((wp, i) => (
                  <circle key={i} cx={wp.x} cy={wp.y} r="4" fill="#3b82f6" />
                ))}

                {/* Other drones paths */}
                {otherDrones.map((drone, di) => (
                  <g key={di}>
                    <path
                      d={`M ${drone.waypoints.map(wp => `${wp.x},${wp.y}`).join(' L ')}`}
                      stroke={drone.color}
                      strokeWidth="1.5"
                      fill="none"
                      opacity="0.6"
                    />
                    {drone.waypoints.map((wp, i) => (
                      <circle key={i} cx={wp.x} cy={wp.y} r="3" fill={drone.color} opacity="0.6" />
                    ))}
                  </g>
                ))}

                {/* Current positions */}
                <circle
                  cx={primaryPos.x}
                  cy={primaryPos.y}
                  r="8"
                  fill="#3b82f6"
                  stroke="#fff"
                  strokeWidth="2"
                >
                  <animate attributeName="r" values="8;12;8" dur="1s" repeatCount="indefinite" />
                </circle>

                {otherDrones.map((drone, di) => {
                  if (currentTime >= drone.timeWindow.start && currentTime <= drone.timeWindow.end) {
                    const progress = ((currentTime - drone.timeWindow.start) /
                      (drone.timeWindow.end - drone.timeWindow.start)) * 100;
                    const pos = interpolatePosition(drone.waypoints, progress, drone.speed);

                    const distance = Math.sqrt(
                      Math.pow(primaryPos.x - pos.x, 2) +
                      Math.pow(primaryPos.y - pos.y, 2) +
                      Math.pow(primaryPos.z - pos.z, 2)
                    );

                    return (
                      <g key={di}>
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r="6"
                          fill={drone.color}
                          stroke="#fff"
                          strokeWidth="1.5"
                        />
                        {distance < SAFETY_BUFFER && (
                          <circle
                            cx={pos.x}
                            cy={pos.y}
                            r="30"
                            fill="none"
                            stroke="#ef4444"
                            strokeWidth="2"
                            opacity="0.5"
                          >
                            <animate attributeName="r" values="30;40;30" dur="1s" repeatCount="indefinite" />
                          </circle>
                        )}
                      </g>
                    );
                  }
                  return null;
                })}

                {/* Safety buffer visualization */}
                <circle
                  cx={primaryPos.x}
                  cy={primaryPos.y}
                  r={SAFETY_BUFFER}
                  fill="none"
                  stroke="#3b82f6"
                  strokeWidth="1"
                  opacity="0.3"
                  strokeDasharray="3,3"
                />
              </svg>

              {/* Legend */}
              <div className="absolute top-4 left-4 bg-slate-800 bg-opacity-90 p-3 rounded text-sm">
                <div className="flex items-center gap-2 mb-1">
                  <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                  <span>Primary Drone</span>
                </div>
                {otherDrones.map((drone, i) => (
                  <div key={i} className="flex items-center gap-2 mb-1">
                    <div className="w-3 h-3 rounded-full" style={{backgroundColor: drone.color}}></div>
                    <span>{drone.id}</span>
                  </div>
                ))}
              </div>

              {/* Altitude indicator */}
              <div className="absolute top-4 right-4 bg-slate-800 bg-opacity-90 p-3 rounded text-sm">
                <div className="font-semibold mb-1">Altitude (m)</div>
                <div className="text-blue-400">Primary: {primaryPos.z.toFixed(1)}</div>
                {otherDrones.map((drone, di) => {
                  if (currentTime >= drone.timeWindow.start && currentTime <= drone.timeWindow.end) {
                    const progress = ((currentTime - drone.timeWindow.start) /
                      (drone.timeWindow.end - drone.timeWindow.start)) * 100;
                    const pos = interpolatePosition(drone.waypoints, progress, drone.speed);
                    return (
                      <div key={di} style={{color: drone.color}}>
                        {drone.id}: {pos.z.toFixed(1)}
                      </div>
                    );
                  }
                  return null;
                })}
              </div>
            </div>

            {/* Controls */}
            <div className="mt-4 flex items-center gap-4">
              <button
                onClick={() => setIsPlaying(!isPlaying)}
                className="bg-blue-600 hover:bg-blue-700 p-3 rounded-lg"
              >
                {isPlaying ? <Pause size={20} /> : <Play size={20} />}
              </button>
              <button
                onClick={reset}
                className="bg-slate-700 hover:bg-slate-600 p-3 rounded-lg"
              >
                <RotateCcw size={20} />
              </button>
              <div className="flex-1">
                <div className="flex justify-between text-sm mb-1">
                  <span>Time: {currentTime}s / 100s</span>
                  <span>{currentTime}%</span>
                </div>
                <div className="w-full bg-slate-700 rounded-full h-2">
                  <div
                    className="bg-blue-500 h-2 rounded-full transition-all"
                    style={{ width: `${currentTime}%` }}
                  ></div>
                </div>
              </div>
            </div>
          </div>

          {/* Status Panel */}
          <div className="bg-slate-800 rounded-lg p-4 flex flex-col overflow-hidden">
            <h2 className="text-xl font-semibold mb-4">Deconfliction Status</h2>

            {deconflictionResult && (
              <div className="flex-1 overflow-y-auto">
                <div className={`p-4 rounded-lg mb-4 ${
                  deconflictionResult.status === 'CLEAR' 
                    ? 'bg-green-900 border-2 border-green-500' 
                    : 'bg-red-900 border-2 border-red-500'
                }`}>
                  <div className="flex items-center gap-2 mb-2">
                    {deconflictionResult.status === 'CLEAR' ? (
                      <CheckCircle className="text-green-400" size={24} />
                    ) : (
                      <AlertTriangle className="text-red-400" size={24} />
                    )}
                    <span className="text-xl font-bold">{deconflictionResult.status}</span>
                  </div>
                  {deconflictionResult.status === 'CONFLICT' && (
                    <p className="text-sm">
                      {deconflictionResult.totalConflicts} conflict point(s) detected
                    </p>
                  )}
                </div>

                {deconflictionResult.status === 'CLEAR' ? (
                  <div className="space-y-3">
                    <div className="bg-slate-700 p-3 rounded">
                      <div className="flex items-center gap-2 text-green-400 mb-2">
                        <CheckCircle size={16} />
                        <span className="font-semibold">All Checks Passed</span>
                      </div>
                      <p className="text-sm text-slate-300">
                        No spatial or temporal conflicts detected. Mission is clear for execution.
                      </p>
                    </div>
                    <div className="bg-slate-700 p-3 rounded">
                      <div className="text-sm">
                        <div className="flex justify-between mb-1">
                          <span className="text-slate-400">Safety Buffer:</span>
                          <span className="font-semibold">{SAFETY_BUFFER}m</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Active Drones:</span>
                          <span className="font-semibold">{otherDrones.length}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <h3 className="font-semibold text-red-400 flex items-center gap-2">
                      <AlertTriangle size={16} />
                      Conflict Details
                    </h3>
                    {deconflictionResult.conflicts.map((conflict, i) => (
                      <div key={i} className="bg-slate-700 p-3 rounded text-sm">
                        <div className="flex items-center gap-2 mb-2">
                          <Clock size={14} className="text-red-400" />
                          <span className="font-semibold">Time: {conflict.time}s</span>
                        </div>
                        <div className="space-y-1 text-slate-300">
                          <div className="flex justify-between">
                            <span>Drone ID:</span>
                            <span className="font-semibold text-white">{conflict.droneId}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Distance:</span>
                            <span className="text-red-400 font-semibold">{conflict.distance}m</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Location:</span>
                            <span className="font-mono text-xs">
                              ({conflict.location.x.toFixed(0)}, {conflict.location.y.toFixed(0)}, {conflict.altitude})
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                    {deconflictionResult.totalConflicts > 5 && (
                      <p className="text-sm text-slate-400 text-center">
                        + {deconflictionResult.totalConflicts - 5} more conflicts
                      </p>
                    )}
                  </div>
                )}

                <div className="mt-4 p-3 bg-slate-900 rounded text-xs">
                  <div className="font-semibold mb-2">System Parameters</div>
                  <div className="space-y-1 text-slate-400">
                    <div>Safety Buffer: {SAFETY_BUFFER}m</div>
                    <div>Check Interval: 2s</div>
                    <div>Dimensions: 4D (X, Y, Z, Time)</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default UAVDeconflictionSystem;