import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters import ByStatus, ByCategory
from models import (BusinessRuleError, EquipmentStatus, FaultStatus, Severity, ValidationError)
from services import EquipmentService


class TestEquipmentService(unittest.TestCase):
    def setUp(self):
        self.svc = EquipmentService()
        self.pg = self.svc.add_playground("Центральний", "вул. Миру, 1", "Дитячий")
        self.eq = self.svc.add_equipment(self.pg.id, "Гойдалка", "Дитяче", 2019, 4)

    def test_add_equipment_invalid_condition(self):
        with self.assertRaises(ValidationError):
            self.svc.add_equipment(self.pg.id, "Лавка", "Відпочинок", 2020, 9)

    def test_add_equipment_unknown_playground(self):
        with self.assertRaises(ValidationError):
            self.svc.add_equipment(99, "Лавка", "Відпочинок", 2020)

    def test_full_repair_cycle(self):
        fault = self.svc.register_fault(self.eq.id, "Зламано ланцюг", Severity.HIGH)
        self.assertEqual(self.eq.status, EquipmentStatus.FAULTY)
        repair = self.svc.start_repair(fault.id, "Бригада №1")
        self.assertEqual(self.eq.status, EquipmentStatus.UNDER_REPAIR)
        self.svc.complete_repair(repair.id, 1500)
        self.assertEqual(self.eq.status, EquipmentStatus.ACTIVE)
        self.assertEqual(fault.status, FaultStatus.RESOLVED)
        self.assertEqual(self.svc.repair_cost_report()["total"], 1500)

    def test_cannot_delete_faulty_equipment(self):
        self.svc.register_fault(self.eq.id, "Тріщина", Severity.MEDIUM)
        with self.assertRaises(BusinessRuleError):
            self.svc.delete_equipment(self.eq.id)

    def test_cannot_delete_playground_with_equipment(self):
        with self.assertRaises(BusinessRuleError):
            self.svc.delete_playground(self.pg.id)

    def test_decommissioned_cannot_get_fault(self):
        self.svc.decommission(self.eq.id)
        with self.assertRaises(BusinessRuleError):
            self.svc.register_fault(self.eq.id, "Щось", Severity.LOW)

    def test_cancel_repair_returns_faulty(self):
        fault = self.svc.register_fault(self.eq.id, "Іржа", Severity.LOW)
        repair = self.svc.start_repair(fault.id, "Іван")
        self.svc.cancel_repair(repair.id)
        self.assertEqual(self.eq.status, EquipmentStatus.FAULTY)
        self.assertEqual(fault.status, FaultStatus.OPEN)

    def test_search_and_strategy_filter(self):
        self.svc.add_equipment(self.pg.id, "Турнік", "Воркаут", 2021)
        self.assertEqual(len(self.svc.search("турн")), 1)
        self.assertEqual(len(self.svc.filter_equipment(ByCategory("воркаут"))), 1)
        self.assertEqual(len(self.svc.filter_equipment(ByStatus(EquipmentStatus.ACTIVE))), 2)


if __name__ == "__main__":
    unittest.main()
