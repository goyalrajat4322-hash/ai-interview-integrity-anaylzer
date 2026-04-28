"""
Test suite for AI Interview Integrity Analyzer services.
Simulates various cheating scenarios for validation.
"""

import sys
import os
import numpy as np
import json

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_lip_sync_service():
    """Test lip sync analysis with various scenarios."""
    from services.lip_sync_service import LipSyncService
    print("\n" + "=" * 50)
    print("TEST: Lip Sync Service")
    print("=" * 50)

    svc = LipSyncService()

    # Scenario 1: Normal speech (mouth open + audio — correlated pattern)
    print("\n--- Scenario 1: Normal speech (mouth moving + audio active) ---")
    for i in range(20):
        # Simulate correlated mouth/audio: both vary together (speaking pattern)
        t = i / 20.0
        openness = 0.12 + 0.08 * abs(np.sin(t * 6))
        energy = 0.03 + 0.04 * abs(np.sin(t * 6))
        result = svc.analyze(openness, energy)
    print(f"  Synced: {result['is_synced']}, Mismatch: {result['mismatch_score']:.3f}")
    assert result["is_synced"], f"Normal speech should be synced (got mismatch={result['mismatch_score']:.3f})"
    print("  ✅ PASSED")

    # Scenario 2: Audio but no mouth movement (external source)
    svc.reset()
    print("\n--- Scenario 2: Audio active but mouth closed (external audio) ---")
    for i in range(20):
        result = svc.analyze(0.02, 0.06)
    print(f"  Synced: {result['is_synced']}, Mismatch: {result['mismatch_score']:.3f}")
    assert not result["is_synced"], "External audio should be detected"
    print("  ✅ PASSED")

    # Scenario 3: Mouth moving but no audio (silent mouthing)
    svc.reset()
    print("\n--- Scenario 3: Mouth moving but no audio (silent mouthing) ---")
    for i in range(20):
        result = svc.analyze(0.18, 0.002)
    print(f"  Synced: {result['is_synced']}, Mismatch: {result['mismatch_score']:.3f}")
    assert not result["is_synced"], "Silent mouthing should be detected"
    print("  ✅ PASSED")

    # Scenario 4: Silence (both inactive)
    svc.reset()
    print("\n--- Scenario 4: Silence (both inactive) ---")
    for i in range(20):
        result = svc.analyze(0.02, 0.002)
    print(f"  Synced: {result['is_synced']}, Mismatch: {result['mismatch_score']:.3f}")
    assert result["is_synced"], "Silence should be synced"
    print("  ✅ PASSED")


def test_behavior_engine():
    """Test behavior engine with simulated scenarios."""
    from services.behavior_engine import BehaviorEngine
    print("\n" + "=" * 50)
    print("TEST: Behavior Engine")
    print("=" * 50)

    engine = BehaviorEngine()

    # Scenario: User looking away frequently
    print("\n--- Scenario: Frequent off-screen gaze ---")
    for i in range(30):
        vision = {
            "gaze": {
                "horizontal_ratio": 0.1 if i % 2 == 0 else 0.5,
                "vertical_ratio": 0.5,
                "is_off_screen": i % 2 == 0,
                "direction": "left" if i % 2 == 0 else "center",
            },
            "head_pose": {"yaw": -35 if i % 2 == 0 else 5, "pitch": 0, "roll": 0},
            "objects": [],
            "person_count": 1,
        }
        result = engine.analyze(vision, {}, {})

    flags = result["flags"]
    flag_types = [f["flag_type"] for f in flags]
    print(f"  Flags: {flag_types}")
    assert "gaze_off_screen" in flag_types, "Should detect off-screen gaze"
    print("  ✅ PASSED: Off-screen gaze detected")

    # Scenario: Phone detected
    engine.reset()
    print("\n--- Scenario: Phone detected ---")
    for i in range(15):
        vision = {
            "gaze": {"horizontal_ratio": 0.5, "vertical_ratio": 0.5,
                      "is_off_screen": False, "direction": "center"},
            "head_pose": {"yaw": 0, "pitch": 0, "roll": 0},
            "objects": [{"class": "cell phone", "confidence": 0.85, "bbox": [10, 10, 100, 200]}],
            "person_count": 1,
        }
        result = engine.analyze(vision, {}, {})

    flags = result["flags"]
    flag_types = [f["flag_type"] for f in flags]
    print(f"  Flags: {flag_types}")
    assert "suspicious_object" in flag_types, "Should detect suspicious object"
    print("  ✅ PASSED: Phone detected")

    # Scenario: Multiple persons
    engine.reset()
    print("\n--- Scenario: Multiple persons in frame ---")
    for i in range(15):
        vision = {
            "gaze": {"horizontal_ratio": 0.5, "vertical_ratio": 0.5,
                      "is_off_screen": False, "direction": "center"},
            "head_pose": {"yaw": 0, "pitch": 0, "roll": 0},
            "objects": [],
            "person_count": 2,
        }
        result = engine.analyze(vision, {}, {})

    flags = result["flags"]
    flag_types = [f["flag_type"] for f in flags]
    print(f"  Flags: {flag_types}")
    assert "multiple_persons" in flag_types, "Should detect multiple persons"
    print("  ✅ PASSED: Multiple persons detected")


def test_scoring_engine():
    """Test scoring engine with various flag combinations."""
    from services.scoring_engine import ScoringEngine
    print("\n" + "=" * 50)
    print("TEST: Scoring Engine")
    print("=" * 50)

    engine = ScoringEngine()
    stats = {"frame_count": 100}

    # Scenario 1: No flags (clean interview)
    print("\n--- Scenario 1: Clean interview (no flags) ---")
    result = engine.compute_score([], stats)
    print(f"  Score: {result['risk_score']}, Level: {result['risk_level']}")
    assert result["risk_score"] == 0, "No flags should give 0 score"
    assert result["risk_level"] == "low"
    print("  ✅ PASSED")

    # Scenario 2: Single medium flag
    engine.reset()
    print("\n--- Scenario 2: Single medium flag (off-screen gaze) ---")
    flags = [{"flag_type": "gaze_off_screen", "severity": "medium",
              "message": "Off-screen gaze", "score_contribution": 40}]
    result = engine.compute_score(flags, stats)
    print(f"  Score: {result['risk_score']}, Level: {result['risk_level']}")
    assert 5 < result["risk_score"] < 30
    print("  ✅ PASSED")

    # Scenario 3: Multiple high flags (probable cheating)
    engine.reset()
    print("\n--- Scenario 3: Multiple high flags (probable cheating) ---")
    flags = [
        {"flag_type": "gaze_off_screen", "severity": "high",
         "message": "Frequent off-screen gaze", "score_contribution": 80},
        {"flag_type": "suspicious_object", "severity": "high",
         "message": "Cell phone detected", "score_contribution": 30},
        {"flag_type": "multiple_speakers", "severity": "high",
         "message": "Multiple speakers", "score_contribution": 50},
        {"flag_type": "lip_sync_mismatch", "severity": "medium",
         "message": "A/V mismatch", "score_contribution": 25},
    ]
    result = engine.compute_score(flags, stats)
    print(f"  Score: {result['risk_score']}, Level: {result['risk_level']}")
    print(f"  Breakdown: {json.dumps(result['breakdown'], indent=2)}")
    assert result["risk_score"] > 40, "Multiple high flags should give high score"
    assert result["risk_level"] in ("medium", "high", "critical")
    print("  ✅ PASSED")


def test_database():
    """Test database operations."""
    import database
    import time
    print("\n" + "=" * 50)
    print("TEST: Database")
    print("=" * 50)

    database.init_db()

    # Use unique ID to avoid conflicts on re-runs
    test_id = f"test-{int(time.time())}"

    # Create session
    session = database.create_session(test_id, "Test Candidate")
    print(f"  Created session: {session}")
    assert session["id"] == test_id

    # Add events
    database.add_event(test_id, 5.0, "object_detected", "Phone detected", "high")
    database.add_event(test_id, 12.0, "gaze_off_screen", "Looking left", "medium")

    # Retrieve
    events = database.get_session_events(test_id)
    print(f"  Events: {len(events)}")
    assert len(events) == 2

    # End session
    database.end_session(test_id, 65.5, [{"type": "test"}])
    session = database.get_session(test_id)
    print(f"  Final score: {session['final_risk_score']}")
    assert session["final_risk_score"] == 65.5
    assert session["status"] == "completed"

    print("  ✅ PASSED")


def main():
    print("\n🧪 AI Interview Integrity Analyzer — Test Suite")
    print("=" * 60)

    test_database()
    test_lip_sync_service()
    test_behavior_engine()
    test_scoring_engine()

    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
