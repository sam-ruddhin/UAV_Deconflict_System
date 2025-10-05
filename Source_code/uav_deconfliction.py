import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional
import json
from datetime import datetime


@dataclass
class Waypoint:
    """Represents a 3D waypoint with spatial coordinates"""
    x: float
    y: float
    z: float  # Altitude

    def to_array(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z])

    def distance_to(self, other: 'Waypoint') -> float:
        """"Calculate Euclidean distance to another waypoint"""
        return np.linalg.norm(self.to_array() - other.to_array())


@dataclass
class TimeWindow:
    """Represents a time window for mission execution"""
    start: float
    end: float

    def overlaps_with(self, other: 'TimeWindow') -> bool:
        """Check if this time window overlaps with another"""
        return not (self.end < other.start or self.start > other.end)

    def duration(self) -> float:
        return self.end - self.start


@dataclass
class Mission:
    """Represents a drone mission with waypoints and timing"""
    drone_id: str
    waypoints: List[Waypoint]
    time_window: TimeWindow
    speed: float = 5.0  # meters per second

    def get_total_distance(self) -> float:
        """Calculate total mission distance"""
        total = 0.0
        for i in range(1, len(self.waypoints)):
            total += self.waypoints[i - 1].distance_to(self.waypoints[i])
        return total

    def interpolate_position(self, time: float) -> Optional[Waypoint]:
        """
        Interpolate drone position at a given time
        Returns None if time is outside mission window
        """
        if time < self.time_window.start or time > self.time_window.end:
            return None

        # Calculate progress through mission
        elapsed = time - self.time_window.start
        distance_traveled = elapsed * self.speed

        # Find position along waypoint path
        accumulated_distance = 0.0
        for i in range(1, len(self.waypoints)):
            segment_start = self.waypoints[i - 1]
            segment_end = self.waypoints[i]
            segment_distance = segment_start.distance_to(segment_end)

            if accumulated_distance + segment_distance >= distance_traveled:
                # Position is in this segment
                t = (distance_traveled - accumulated_distance) / segment_distance
                return Waypoint(
                    x=segment_start.x + t * (segment_end.x - segment_start.x),
                    y=segment_start.y + t * (segment_end.y - segment_start.y),
                    z=segment_start.z + t * (segment_end.z - segment_start.z)
                )

            accumulated_distance += segment_distance

        # Return final waypoint if we've completed the mission
        return self.waypoints[-1]


@dataclass
class Conflict:
    """Represents a detected conflict between drones"""
    time: float
    primary_drone_id: str
    conflicting_drone_id: str
    location: Waypoint
    distance: float
    safety_buffer: float

    def to_dict(self) -> Dict:
        return {
            'time': self.time,
            'primary_drone': self.primary_drone_id,
            'conflicting_drone': self.conflicting_drone_id,
            'location': {
                'x': self.location.x,
                'y': self.location.y,
                'z': self.location.z
            },
            'distance': self.distance,
            'safety_buffer': self.safety_buffer,
            'severity': 'CRITICAL' if self.distance < self.safety_buffer * 0.5 else 'WARNING'
        }


class DeconflictionSystem:
    """
    Central deconfliction service for UAV operations
    Performs 4D spatiotemporal conflict detection
    """

    def __init__(self, safety_buffer: float = 50.0, time_resolution: float = 0.5):
        """
        Initialize deconfliction system

        Args:
            safety_buffer: Minimum safe separation distance (meters)
            time_resolution: Time step for conflict checking (seconds)
        """
        self.safety_buffer = safety_buffer
        self.time_resolution = time_resolution
        self.registered_missions: List[Mission] = []

    def register_mission(self, mission: Mission) -> None:
        """Register a mission in the system"""
        self.registered_missions.append(mission)

    def clear_missions(self) -> None:
        """Clear all registered missions"""
        self.registered_missions = []

    def check_mission(self, primary_mission: Mission) -> Tuple[str, List[Conflict]]:
        """
        Check if a mission is safe to execute

        Args:
            primary_mission: The mission to validate

        Returns:
            Tuple of (status, conflicts) where status is 'CLEAR' or 'CONFLICT'
        """
        conflicts = []

        # Determine time range to check
        max_time = max(
            primary_mission.time_window.end,
            max([m.time_window.end for m in self.registered_missions] + [0])
        )
        min_time = min(
            primary_mission.time_window.start,
            min([m.time_window.start for m in self.registered_missions] + [float('inf')])
        )

        # Check at each time step
        current_time = min_time
        while current_time <= max_time:
            primary_pos = primary_mission.interpolate_position(current_time)

            if primary_pos is not None:
                # Check against all registered missions
                for other_mission in self.registered_missions:
                    other_pos = other_mission.interpolate_position(current_time)

                    if other_pos is not None:
                        distance = primary_pos.distance_to(other_pos)

                        if distance < self.safety_buffer:
                            conflicts.append(Conflict(
                                time=current_time,
                                primary_drone_id=primary_mission.drone_id,
                                conflicting_drone_id=other_mission.drone_id,
                                location=primary_pos,
                                distance=distance,
                                safety_buffer=self.safety_buffer
                            ))

            current_time += self.time_resolution

        status = 'CLEAR' if len(conflicts) == 0 else 'CONFLICT'
        return status, conflicts

    def generate_report(self, primary_mission: Mission,
                        status: str, conflicts: List[Conflict]) -> Dict:
        """Generate a detailed deconfliction report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'primary_mission': {
                'drone_id': primary_mission.drone_id,
                'waypoints': len(primary_mission.waypoints),
                'time_window': {
                    'start': primary_mission.time_window.start,
                    'end': primary_mission.time_window.end
                },
                'total_distance': primary_mission.get_total_distance()
            },
            'status': status,
            'total_conflicts': len(conflicts),
            'safety_buffer': self.safety_buffer,
            'registered_drones': len(self.registered_missions),
            'conflicts': [c.to_dict() for c in conflicts[:10]]  # Limit for readability
        }

        if len(conflicts) > 10:
            report['additional_conflicts'] = len(conflicts) - 10

        return report


class Visualizer:
    """Visualization system for drone trajectories and conflicts"""

    def __init__(self, deconfliction_system: DeconflictionSystem):
        self.system = deconfliction_system

    def plot_2d_trajectories(self, primary_mission: Mission,
                             conflicts: List[Conflict],
                             save_path: str = 'trajectory_2d.png'):
        """Generate 2D top-down view of trajectories"""
        fig, ax = plt.subplots(figsize=(12, 8))

        # Plot primary mission
        primary_x = [wp.x for wp in primary_mission.waypoints]
        primary_y = [wp.y for wp in primary_mission.waypoints]
        ax.plot(primary_x, primary_y, 'b-o', linewidth=2, markersize=8,
                label=f'Primary ({primary_mission.drone_id})')

        # Plot registered missions
        colors = ['red', 'orange', 'green', 'purple', 'brown']
        for idx, mission in enumerate(self.system.registered_missions):
            color = colors[idx % len(colors)]
            x = [wp.x for wp in mission.waypoints]
            y = [wp.y for wp in mission.waypoints]
            ax.plot(x, y, color=color, linestyle='--', marker='o',
                    linewidth=1.5, alpha=0.7, label=f'{mission.drone_id}')

        # Plot conflict locations
        if conflicts:
            conflict_x = [c.location.x for c in conflicts]
            conflict_y = [c.location.y for c in conflicts]
            ax.scatter(conflict_x, conflict_y, c='red', s=100, marker='X',
                       edgecolors='yellow', linewidths=2, label='Conflicts', zorder=5)

        ax.set_xlabel('X Position (m)', fontsize=12)
        ax.set_ylabel('Y Position (m)', fontsize=12)
        ax.set_title('UAV Trajectory Analysis - Top View', fontsize=14, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal')

        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"2D trajectory plot saved to {save_path}")
        plt.close()

    def plot_3d_trajectories(self, primary_mission: Mission,
                             conflicts: List[Conflict],
                             save_path: str = 'trajectory_3d.png'):
        """Generate 3D visualization of trajectories with altitude"""
        fig = plt.figure(figsize=(14, 10))
        ax = fig.add_subplot(111, projection='3d')

        # Plot primary mission
        primary_x = [wp.x for wp in primary_mission.waypoints]
        primary_y = [wp.y for wp in primary_mission.waypoints]
        primary_z = [wp.z for wp in primary_mission.waypoints]
        ax.plot(primary_x, primary_y, primary_z, 'b-o', linewidth=3,
                markersize=8, label=f'Primary ({primary_mission.drone_id})')

        # Plot registered missions
        colors = ['red', 'orange', 'green', 'purple', 'brown']
        for idx, mission in enumerate(self.system.registered_missions):
            color = colors[idx % len(colors)]
            x = [wp.x for wp in mission.waypoints]
            y = [wp.y for wp in mission.waypoints]
            z = [wp.z for wp in mission.waypoints]
            ax.plot(x, y, z, color=color, linestyle='--', marker='o',
                    linewidth=2, alpha=0.7, label=f'{mission.drone_id}')

        # Plot conflict locations
        if conflicts:
            conflict_x = [c.location.x for c in conflicts]
            conflict_y = [c.location.y for c in conflicts]
            conflict_z = [c.location.z for c in conflicts]
            ax.scatter(conflict_x, conflict_y, conflict_z, c='red', s=150,
                       marker='X', edgecolors='yellow', linewidths=2,
                       label='Conflicts', zorder=5)

        ax.set_xlabel('X Position (m)', fontsize=11)
        ax.set_ylabel('Y Position (m)', fontsize=11)
        ax.set_zlabel('Altitude (m)', fontsize=11)
        ax.set_title('UAV Trajectory Analysis - 3D View', fontsize=14, fontweight='bold')
        ax.legend(loc='best')

        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"3D trajectory plot saved to {save_path}")
        plt.close()

    def create_animation(self, primary_mission: Mission,
                         conflicts: List[Conflict],
                         save_path: str = 'animation.gif',
                         duration: float = 10.0):
        """Create animated visualization of drone movements"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

        # Determine time range
        all_missions = [primary_mission] + self.system.registered_missions
        max_time = max([m.time_window.end for m in all_missions])
        min_time = min([m.time_window.start for m in all_missions])

        # Setup 2D plot
        for mission in self.system.registered_missions:
            x = [wp.x for wp in mission.waypoints]
            y = [wp.y for wp in mission.waypoints]
            ax1.plot(x, y, '--', alpha=0.3, color='gray')

        primary_x = [wp.x for wp in primary_mission.waypoints]
        primary_y = [wp.y for wp in primary_mission.waypoints]
        ax1.plot(primary_x, primary_y, 'b--', alpha=0.3)

        primary_dot, = ax1.plot([], [], 'bo', markersize=12, label='Primary')
        other_dots = []
        for i in range(len(self.system.registered_missions)):
            dot, = ax1.plot([], [], 'ro', markersize=10, alpha=0.7)
            other_dots.append(dot)

        ax1.set_xlabel('X Position (m)')
        ax1.set_ylabel('Y Position (m)')
        ax1.set_title('Top View')
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        # Setup altitude plot
        time_text = ax2.text(0.02, 0.95, '', transform=ax2.transAxes,
                             fontsize=12, verticalalignment='top',
                             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        def init():
            primary_dot.set_data([], [])
            for dot in other_dots:
                dot.set_data([], [])
            time_text.set_text('')
            return [primary_dot] + other_dots + [time_text]

        def animate(frame):
            current_time = min_time + (max_time - min_time) * frame / 100

            # Update primary drone
            primary_pos = primary_mission.interpolate_position(current_time)
            if primary_pos:
                primary_dot.set_data([primary_pos.x], [primary_pos.y])

            # Update other drones
            for idx, mission in enumerate(self.system.registered_missions):
                pos = mission.interpolate_position(current_time)
                if pos:
                    other_dots[idx].set_data([pos.x], [pos.y])
                else:
                    other_dots[idx].set_data([], [])

            # Check for conflicts at this time
            conflict_now = any(abs(c.time - current_time) < 0.5 for c in conflicts)
            if conflict_now:
                ax1.set_facecolor('#ffcccc')
            else:
                ax1.set_facecolor('white')

            time_text.set_text(f'Time: {current_time:.1f}s')

            # Update altitude chart
            ax2.clear()
            ax2.set_xlabel('Time (s)')
            ax2.set_ylabel('Altitude (m)')
            ax2.set_title('Altitude Profile')

            times = np.linspace(min_time, max_time, 50)
            primary_alts = []
            for t in times:
                pos = primary_mission.interpolate_position(t)
                primary_alts.append(pos.z if pos else None)
            ax2.plot(times, primary_alts, 'b-', linewidth=2, label='Primary')
            ax2.axvline(current_time, color='red', linestyle='--', alpha=0.5)
            ax2.legend()
            ax2.grid(True, alpha=0.3)

            return [primary_dot] + other_dots + [time_text]

        anim = FuncAnimation(fig, animate, init_func=init, frames=100,
                             interval=duration * 10, blit=True)

        anim.save(save_path, writer='pillow', fps=10)
        print(f"Animation saved to {save_path}")
        plt.close()


# Test scenarios and example usage
def create_test_scenarios():
    """Create test scenarios for demonstration"""

    # Scenario 1: Conflict scenario
    primary_conflict = Mission(
        drone_id="PRIMARY-001",
        waypoints=[
            Waypoint(50, 50, 100),
            Waypoint(150, 100, 120),
            Waypoint(250, 150, 100),
            Waypoint(350, 100, 110),
            Waypoint(450, 50, 100)
        ],
        time_window=TimeWindow(0, 100),
        speed=5.0
    )

    other_drones_conflict = [
        Mission(
            drone_id="DRONE-001",
            waypoints=[
                Waypoint(100, 200, 105),
                Waypoint(200, 150, 115),
                Waypoint(300, 100, 105)
            ],
            time_window=TimeWindow(20, 60),
            speed=4.0
        ),
        Mission(
            drone_id="DRONE-002",
            waypoints=[
                Waypoint(400, 150, 108),
                Waypoint(350, 100, 112),
                Waypoint(300, 50, 108)
            ],
            time_window=TimeWindow(40, 80),
            speed=3.5
        )
    ]

    # Scenario 2: Safe scenario
    primary_safe = Mission(
        drone_id="PRIMARY-002",
        waypoints=[
            Waypoint(50, 50, 100),
            Waypoint(150, 100, 120),
            Waypoint(250, 150, 100),
            Waypoint(350, 100, 110),
            Waypoint(450, 50, 100)
        ],
        time_window=TimeWindow(0, 100),
        speed=5.0
    )

    other_drones_safe = [
        Mission(
            drone_id="DRONE-003",
            waypoints=[
                Waypoint(100, 300, 150),
                Waypoint(200, 350, 160),
                Waypoint(300, 300, 150)
            ],
            time_window=TimeWindow(0, 50),
            speed=4.0
        ),
        Mission(
            drone_id="DRONE-004",
            waypoints=[
                Waypoint(400, 250, 80),
                Waypoint(300, 280, 85),
                Waypoint(200, 250, 80)
            ],
            time_window=TimeWindow(60, 100),
            speed=3.0
        )
    ]

    return (primary_conflict, other_drones_conflict), (primary_safe, other_drones_safe)


def main():
    """Main execution function"""
    print("=" * 60)
    print("UAV STRATEGIC DECONFLICTION SYSTEM")
    print("4D Spatiotemporal Conflict Detection")
    print("=" * 60)
    print()

    # Create deconfliction system
    system = DeconflictionSystem(safety_buffer=50.0, time_resolution=0.5)
    visualizer = Visualizer(system)

    # Get test scenarios
    conflict_scenario, safe_scenario = create_test_scenarios()

    # Test Scenario 1: Conflict Detection
    print("\n--- SCENARIO 1: CONFLICT DETECTION ---")
    primary_mission, other_drones = conflict_scenario

    # Register other drones
    for drone in other_drones:
        system.register_mission(drone)

    # Check primary mission
    status, conflicts = system.check_mission(primary_mission)
    report = system.generate_report(primary_mission, status, conflicts)

    print(f"\nStatus: {status}")
    print(f"Total Conflicts: {len(conflicts)}")

    if conflicts:
        print("\nConflict Details (first 5):")
        for i, conflict in enumerate(conflicts[:5], 1):
            print(f"  {i}. Time: {conflict.time:.1f}s | "
                  f"Drone: {conflict.conflicting_drone_id} | "
                  f"Distance: {conflict.distance:.2f}m | "
                  f"Location: ({conflict.location.x:.1f}, "
                  f"{conflict.location.y:.1f}, {conflict.location.z:.1f})")

    # Generate visualizations
    visualizer.plot_2d_trajectories(primary_mission, conflicts, 'conflict_2d.png')
    visualizer.plot_3d_trajectories(primary_mission, conflicts, 'conflict_3d.png')

    # Save report
    with open('../Examples/conflict_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    print("\nDetailed report saved to conflict_report.json")

    # Test Scenario 2: Safe Mission
    print("\n--- SCENARIO 2: SAFE MISSION ---")
    system.clear_missions()
    primary_mission, other_drones = safe_scenario

    for drone in other_drones:
        system.register_mission(drone)

    status, conflicts = system.check_mission(primary_mission)
    report = system.generate_report(primary_mission, status, conflicts)

    print(f"\nStatus: {status}")
    print(f"Total Conflicts: {len(conflicts)}")

    # Generate visualizations
    visualizer.plot_2d_trajectories(primary_mission, conflicts, 'safe_2d.png')
    visualizer.plot_3d_trajectories(primary_mission, conflicts, 'safe_3d.png')

    # Save report
    with open('../Examples/safe_report.json', 'w') as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    print("\nGenerated files:")
    print("  - conflict_2d.png, conflict_3d.png")
    print("  - safe_2d.png, safe_3d.png")
    print("  - conflict_report.json, safe_report.json")



if __name__ == "__main__":
    main()
