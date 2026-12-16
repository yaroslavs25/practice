import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Equipment, EquipmentStatus, InvalidTransitionError


class TestEquipmentTransitions(unittest.TestCase):
    def setUp(self):
        self.eq = Equipment(1, 1, "Турнік", "Воркаут", 2020)

    def test_allowed_transition(self):
        self.eq.change_status(EquipmentStatus.FAULTY)
        self.assertEqual(self.eq.status, EquipmentStatus.FAULTY)

    def test_forbidden_transition(self):
        with self.assertRaises(InvalidTransitionError):
            self.eq.change_status(EquipmentStatus.UNDER_REPAIR)

    def test_decommissioned_is_final(self):
        self.eq.change_status(EquipmentStatus.DECOMMISSIONED)
        with self.assertRaises(InvalidTransitionError):
            self.eq.change_status(EquipmentStatus.ACTIVE)


if __name__ == "__main__":
    unittest.main()
