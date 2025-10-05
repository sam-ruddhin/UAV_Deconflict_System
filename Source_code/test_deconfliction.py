import unittest
import numpy as np
from Source_code.uav_deconfliction import (
    Waypoint, TimeWindow, Mission,
    DeconflictionSystem, Conflict
)


class TestWaypoint(unittest.TestCase):
    """Test Waypoint class functionality"""

    def test_waypoint_creation(self):
        """Test basic waypoint creation"""
        wp = Waypoint(100, 200, 300)
        self.assertEqual(wp.x, 100)
        self.assertEqual(wp.y, 200)
        self.assertEqual(wp.z, 300)

    def test_waypoint_distance_calculation(self):
        """Test distance calculation between waypoints"""
        wp1 = Waypoint(0, 0, 0)
        wp2 = Waypoint(3, 4, 0)
        distance = wp1.distance_to(wp2)
        self.assertAlmostEqual(distance, 5.0, places=2)

    def test_waypoint_3d_distance(self):
        """Test 3D distance calculation"""
        wp1 = Waypoint(0, 0, 0)
        wp2 = Waypoint(1, 1, 1)
        distance = wp1.distance_to(wp2)
        expected = np.sqrt(3)
        self.assertAlmostEqual(distance, expected, places=2)

    def test_waypoint_same_location(self):
        """Test distance when waypoints are at same location"""
        wp1 = Waypoint(100, 200, 300)
        wp2 = Waypoint(100, 200, 300)
        distance = wp1.distance_to(wp2)
        self.assertEqual(distance, 0.0)


class TestTimeWindow(unittest.TestCase):
    """Test TimeWindow class functionality"""

    def test_time_window_creation(self):
        """Test basic time window creation"""
        tw = TimeWindow(0, 100)
        self.assertEqual(tw.start, 0)
        self.assertEqual(tw.end, 100)

    def test_time_window_overlap_true(self):
        """Test overlapping time windows"""
        tw1 = TimeWindow(0, 50)
        tw2 = TimeWindow(25, 75)
        self.assertTrue(tw1.overlaps_with(tw2))
        self.assertTrue(tw2.overlaps_with(tw1))

    def test_time_window_overlap_false(self):
        """Test non-overlapping time windows"""
        tw1 = TimeWindow(0, 50)
        tw2 = TimeWindow(51, 100)
        self.assertFalse(tw1.overlaps_with(tw2))

    def test_time_window_adjacent(self):
        """Test adjacent time windows (no overlap)"""
        tw1 = TimeWindow(0, 50)
        tw2 = TimeWindow(50, 100)
        self.assertFalse(tw1.overlaps_with(tw2))

    def test_time_window_contained(self):
        """Test one time window contained in another"""
        tw1 = TimeWindow(0, 100)
        tw2 = TimeWindow(25, 75)
        self.assertTrue(tw1.overlaps_with(tw2))
        self.assertTrue(tw2.overlaps_with(tw1))

    def test_time_window_duration(self):
        """Test duration calculation"""
        tw = TimeWindow(10, 60)
        self.assertEqual(tw.duration(), 50)


class TestMission(unittest.TestCase):
    """Test Mission class functionality"""

    def setUp(self):
        """Set up test missions"""
        self.simple_mission = Mission(
            drone_id="TEST-001",
            waypoints=[
                Waypoint(0, 0, 100),
                Waypoint(100, 0, 100),
                Waypoint(200, 0, 100)
            ],
            time_window=TimeWindow(0, 100),
            speed=5.0
        )

    def test_mission_creation(self):
        """Test basic mission creation"""
        self.assertEqual(self.simple_mission.drone_id, "TEST-001")
        self.assertEqual(len(self.simple_mission.waypoints), 3)
        self.assertEqual(self.simple_mission.speed, 5.0)

    def test_total_distance_calculation(self):
        """Test total mission distance"""
        distance = self.simple_mission.get_total_distance()
        self.assertAlmostEqual(distance, 200.0, places=2)

    def test_interpolate_position_start(self):
        """Test position at mission start"""
        pos = self.simple_mission.interpolate_position(0)
        self.assertIsNotNone(pos)
        self.assertAlmostEqual(pos.x, 0, places=1)
        self.assertAlmostEqual(pos.y, 0, places=1)

    def test_interpolate_position_middle(self):
        """Test position interpolation at midpoint"""
        # At t=20, drone has traveled 20*5=100m (halfway)
        pos = self.simple_mission.interpolate_position(20)
        self.assertIsNotNone(pos)
        self.assertAlmostEqual(pos.x, 100, places=1)

    def test_interpolate_position_outside_window(self):
        """Test position outside time window"""
        pos_before = self.simple_mission.interpolate_position(-10)
        pos_after = self.simple_mission.interpolate_position(200)
        self.assertIsNone(pos_before)
        self.assertIsNone(pos_after)

    def test_interpolate_position_between_waypoints(self):
        """Test position between waypoints"""
        pos = self.simple_mission.interpolate_position(10)
        self.assertIsNotNone(pos)
        self.assertTrue(0 < pos.x < 100)


class TestDeconflictionSystem(unittest.TestCase):
    """Test DeconflictionSystem functionality"""

    def setUp(self):
        """Set up test system and missions"""
        self.system = DeconflictionSystem(safety_buffer=50.0, time_resolution=1.0)

        # Create test missions
        self.primary_mission = Mission(
            drone_id="PRIMARY",
            waypoints=[
                Waypoint(0, 0, 100),
                Waypoint(100, 100, 100)
            ],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

        self.conflicting_mission = Mission(
            drone_id="CONFLICT",
            waypoints=[
                Waypoint(50, 50, 100),
                Waypoint(150, 50, 100)
            ],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

        self.safe_mission = Mission(
            drone_id="SAFE",
            waypoints=[
                Waypoint(200, 200, 100),
                Waypoint(300, 300, 100)
            ],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

    def test_system_initialization(self):
        """Test system initialization"""
        self.assertEqual(self.system.safety_buffer, 50.0)
        self.assertEqual(self.system.time_resolution, 1.0)
        self.assertEqual(len(self.system.registered_missions), 0)

    def test_register_mission(self):
        """Test mission registration"""
        self.system.register_mission(self.safe_mission)
        self.assertEqual(len(self.system.registered_missions), 1)

    def test_clear_missions(self):
        """Test clearing registered missions"""
        self.system.register_mission(self.safe_mission)
        self.system.clear_missions()
        self.assertEqual(len(self.system.registered_missions), 0)

    def test_conflict_detection(self):
        """Test conflict detection with conflicting missions"""
        self.system.register_mission(self.conflicting_mission)
        status, conflicts = self.system.check_mission(self.primary_mission)

        self.assertEqual(status, 'CONFLICT')
        self.assertGreater(len(conflicts), 0)

    def test_safe_mission_detection(self):
        """Test no conflicts with safe missions"""
        self.system.register_mission(self.safe_mission)
        status, conflicts = self.system.check_mission(self.primary_mission)

        self.assertEqual(status, 'CLEAR')
        self.assertEqual(len(conflicts), 0)

    def test_conflict_details(self):
        """Test conflict object contains correct information"""
        self.system.register_mission(self.conflicting_mission)
        status, conflicts = self.system.check_mission(self.primary_mission)

        if conflicts:
            conflict = conflicts[0]
            self.assertEqual(conflict.primary_drone_id, "PRIMARY")
            self.assertEqual(conflict.conflicting_drone_id, "CONFLICT")
            self.assertGreater(conflict.distance, 0)
            self.assertLess(conflict.distance, self.system.safety_buffer)

    def test_multiple_drones(self):
        """Test with multiple registered drones"""
        self.system.register_mission(self.safe_mission)
        self.system.register_mission(self.conflicting_mission)

        status, conflicts = self.system.check_mission(self.primary_mission)
        self.assertEqual(status, 'CONFLICT')

        # Should only conflict with one drone
        unique_drones = set(c.conflicting_drone_id for c in conflicts)
        self.assertEqual(len(unique_drones), 1)
        self.assertIn("CONFLICT", unique_drones)

    def test_temporal_separation(self):
        """Test drones separated by time don't conflict"""
        early_mission = Mission(
            drone_id="EARLY",
            waypoints=[
                Waypoint(0, 0, 100),
                Waypoint(100, 100, 100)
            ],
            time_window=TimeWindow(0, 20),
            speed=5.0
        )

        late_mission = Mission(
            drone_id="LATE",
            waypoints=[
                Waypoint(0, 0, 100),
                Waypoint(100, 100, 100)
            ],
            time_window=TimeWindow(30, 50),
            speed=5.0
        )

        self.system.register_mission(early_mission)
        status, conflicts = self.system.check_mission(late_mission)

        self.assertEqual(status, 'CLEAR')
        self.assertEqual(len(conflicts), 0)

    def test_vertical_separation(self):
        """Test drones separated by altitude"""
        high_mission = Mission(
            drone_id="HIGH",
            waypoints=[
                Waypoint(0, 0, 200),
                Waypoint(100, 100, 200)
            ],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

        low_mission = Mission(
            drone_id="LOW",
            waypoints=[
                Waypoint(0, 0, 100),
                Waypoint(100, 100, 100)
            ],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

        self.system.clear_missions()
        self.system.register_mission(low_mission)
        status, conflicts = self.system.check_mission(high_mission)

        # 100m vertical separation should be safe with 50m buffer
        self.assertEqual(status, 'CLEAR')


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""

    def test_exact_safety_buffer_distance(self):
        """Test drones exactly at safety buffer distance"""
        system = DeconflictionSystem(safety_buffer=50.0)

        mission1 = Mission(
            drone_id="DRONE1",
            waypoints=[Waypoint(0, 0, 100), Waypoint(0, 0, 100)],
            time_window=TimeWindow(0, 10),
            speed=0
        )

        mission2 = Mission(
            drone_id="DRONE2",
            waypoints=[Waypoint(50, 0, 100), Waypoint(50, 0, 100)],
            time_window=TimeWindow(0, 10),
            speed=0
        )

        system.register_mission(mission2)
        status, conflicts = system.check_mission(mission1)

        # Exactly at buffer distance should not conflict
        self.assertEqual(status, 'CLEAR')

    def test_single_waypoint_mission(self):
        """Test mission with only one waypoint (stationary)"""
        mission = Mission(
            drone_id="STATIONARY",
            waypoints=[Waypoint(100, 100, 100)],
            time_window=TimeWindow(0, 50),
            speed=5.0
        )

        pos = mission.interpolate_position(25)
        self.assertIsNotNone(pos)
        self.assertEqual(pos.x, 100)
        self.assertEqual(pos.y, 100)

    def test_zero_duration_mission(self):
        """Test mission with zero duration"""
        mission = Mission(
            drone_id="INSTANT",
            waypoints=[Waypoint(0, 0, 100), Waypoint(100, 0, 100)],
            time_window=TimeWindow(50, 50),
            speed=5.0
        )

        self.assertEqual(mission.time_window.duration(), 0)

    def test_negative_coordinates(self):
        """Test missions with negative coordinates"""
        mission = Mission(
            drone_id="NEGATIVE",
            waypoints=[
                Waypoint(-100, -100, 100),
                Waypoint(100, 100, 100)
            ],
            time_window=TimeWindow(0, 50),
            speed=5.0
        )

        distance = mission.get_total_distance()
        expected = np.sqrt(200 ** 2 + 200 ** 2)
        self.assertAlmostEqual(distance, expected, places=1)


class TestPerformance(unittest.TestCase):
    """Test system performance and scalability"""

    def test_many_waypoints(self):
        """Test mission with many waypoints"""
        waypoints = [Waypoint(i * 10, i * 10, 100) for i in range(100)]
        mission = Mission(
            drone_id="MANY_WP",
            waypoints=waypoints,
            time_window=TimeWindow(0, 500),
            speed=5.0
        )

        distance = mission.get_total_distance()
        self.assertGreater(distance, 0)

    def test_many_registered_drones(self):
        """Test system with many registered drones"""
        system = DeconflictionSystem()

        # Register 20 drones in different areas
        for i in range(20):
            mission = Mission(
                drone_id=f"DRONE-{i:03d}",
                waypoints=[
                    Waypoint(i * 100, i * 100, 100),
                    Waypoint((i + 1) * 100, (i + 1) * 100, 100)
                ],
                time_window=TimeWindow(i * 10, (i + 1) * 10),
                speed=5.0
            )
            system.register_mission(mission)

        primary = Mission(
            drone_id="PRIMARY",
            waypoints=[Waypoint(0, 0, 100), Waypoint(100, 100, 100)],
            time_window=TimeWindow(0, 50),
            speed=2.0
        )

        status, conflicts = system.check_mission(primary)
        # Should execute without errors
        self.assertIn(status, ['CLEAR', 'CONFLICT'])


def run_tests():
    """Run all tests and print results"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestWaypoint))
    suite.addTests(loader.loadTestsFromTestCase(TestTimeWindow))
    suite.addTests(loader.loadTestsFromTestCase(TestMission))
    suite.addTests(loader.loadTestsFromTestCase(TestDeconflictionSystem))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformance))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("=" * 60)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)