from math import dist

import pytest

from batting import LEAD
from pitcher import FEET, pose_at
from screen import Screen
from stadium import MOUND, RELEASE


def test_release_matches_hand_and_original_ball_position():
    hand = pose_at(0).hand
    world = tuple(m + h - f for m, h, f in zip(MOUND, hand, FEET, strict=True))
    assert world == RELEASE == (308, 130)
    assert LEAD == 1.25
    assert dist(pose_at(-0.001).hand, hand) <= 1


@pytest.mark.parametrize("target", [(542, 406), (640, 486), (738, 550)])
def test_original_flight_samples(target):
    # Golden positions are on the half-size field, before the display upscale.
    for u in (0, 0.125, 0.25, 0.5, 0.75, 0.875, 1):
        v = 0.43 * u + 0.57 * u * u
        expected = (
            308 + (target[0] / 2 - 308) * v,
            130 + (target[1] / 2 - 130) * v - 20 * u * (1 - u),
        )
        assert Screen.position(u, *target) == pytest.approx(expected)


def test_weight_transfer_over_fixed_feet():
    at_lift = pose_at(-0.54)
    assert at_lift.front_knee[1] < at_lift.belt[1]
    assert abs(at_lift.belt[0] - at_lift.pivot[0]) <= 2
    assert {pose_at(i / 100).pivot for i in range(-125, -3)} == {(33, 69)}
    assert {pose_at(i / 100).plant for i in range(-16, 58)} == {(50, 69)}
    assert pose_at(-0.16).glove[0] > pose_at(0).glove[0]
    finish = pose_at(0.23)
    assert finish.hand[0] > finish.front_knee[0]
    assert finish.pivot[1] < finish.belt[1]
    assert finish.chin[1] > pose_at(0).chin[1]
    assert pose_at(-LEAD) == pose_at(1)


def test_no_joint_teleports_and_at_least_one_foot_grounded():
    previous = pose_at(-LEAD)
    for i in range(-149, 121):
        current = pose_at(i / 120)
        assert max(current.pivot[1], current.plant[1]) == 69
        for a, b in zip(previous, current, strict=True):
            assert dist(a, b) < 8
        previous = current
