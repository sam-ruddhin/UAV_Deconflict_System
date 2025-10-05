"""
Performance benchmarking for UAV Deconfliction System
"""

import time
import numpy as np
from uav_deconfliction import (
    DeconflictionSystem, Mission, Waypoint, TimeWindow
)


def generate_random_mission(drone_id: str,
                            num_waypoints: int = 5) -> Mission:
    """Generate a random mission for testing"""
    waypoints = [
        Waypoint(
            x=np.random.uniform(0, 1000),
            y=np.random.uniform(0, 1000),
            z=np.random.uniform(50, 200)
        )
        for _ in range(num_waypoints)
    ]

    return Mission(
        drone_id=drone_id,
        waypoints=waypoints,
        time_window=TimeWindow(
            start=np.random.uniform(0, 50),
            end=np.random.uniform(50, 150)
        ),
        speed=np.random.uniform(3, 7)
    )


def benchmark_conflict_detection(num_drones: int,
                                 num_iterations: int = 10):
    """Benchmark conflict detection performance"""
    print(f"\nBenchmarking with {num_drones} drones...")

    times = []

    for i in range(num_iterations):
        # Create system
        system = DeconflictionSystem(safety_buffer=50.0)

        # Register missions
        for j in range(num_drones):
            mission = generate_random_mission(f"DRONE-{j:03d}")
            system.register_mission(mission)

        # Create primary mission
        primary = generate_random_mission("PRIMARY")

        # Measure time
        start_time = time.time()
        status, conflicts = system.check_mission(primary)
        elapsed = time.time() - start_time

        times.append(elapsed)

    avg_time = np.mean(times)
    std_time = np.std(times)

    print(f"Average time: {avg_time * 1000:.2f} ms")
    print(f"Std deviation: {std_time * 1000:.2f} ms")
    print(f"Min time: {min(times) * 1000:.2f} ms")
    print(f"Max time: {max(times) * 1000:.2f} ms")

    return avg_time


def run_benchmarks():
    """Run comprehensive benchmarks"""
    print("=" * 60)
    print("UAV DECONFLICTION SYSTEM - PERFORMANCE BENCHMARKS")
    print("=" * 60)

    drone_counts = [5, 10, 20, 50, 100]
    results = {}

    for count in drone_counts:
        avg_time = benchmark_conflict_detection(count)
        results[count] = avg_time

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"{'Drones':<10} {'Avg Time (ms)':<15} {'Throughput (checks/s)':<20}")
    print("-" * 60)

    for count, avg_time in results.items():
        throughput = 1 / avg_time if avg_time > 0 else 0
        print(f"{count:<10} {avg_time * 1000:<15.2f} {throughput:<20.2f}")

    print("=" * 60)


if __name__ == "__main__":
    run_benchmarks()