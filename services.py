"""Бізнес-логіка системи обліку обладнання спортивних майданчиків."""
from datetime import date
from typing import List, Optional

from filters import FilterStrategy
from models import (BusinessRuleError, Equipment, EquipmentStatus, Fault, FaultStatus,
                    Playground, Repair, RepairStatus, Severity, ValidationError)


def _require_text(value: str, field: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"Поле «{field}» не може бути порожнім")
    return value


def _check_condition(value: int) -> int:
    if not isinstance(value, int) or not 1 <= value <= 5:
        raise ValidationError("Технічний стан має бути цілим числом від 1 до 5")
    return value


class EquipmentService:
    def __init__(self) -> None:
        self.playgrounds: dict[int, Playground] = {}
        self.equipment: dict[int, Equipment] = {}
        self.faults: dict[int, Fault] = {}
        self.repairs: dict[int, Repair] = {}
        self._ids = {"pg": 0, "eq": 0, "fault": 0, "repair": 0}

    def _next_id(self, key: str) -> int:
        self._ids[key] += 1
        return self._ids[key]

    # ---------- Майданчики ----------
    def add_playground(self, name: str, address: str, kind: str) -> Playground:
        pg = Playground(self._next_id("pg"), _require_text(name, "назва"),
                        _require_text(address, "адреса"), _require_text(kind, "тип"))
        self.playgrounds[pg.id] = pg
        return pg

    def get_playground(self, pg_id: int) -> Playground:
        if pg_id not in self.playgrounds:
            raise ValidationError(f"Майданчик #{pg_id} не знайдено")
        return self.playgrounds[pg_id]

    def delete_playground(self, pg_id: int) -> None:
        self.get_playground(pg_id)
        if any(e.playground_id == pg_id for e in self.equipment.values()):
            raise BusinessRuleError("Не можна видалити майданчик, на якому є обладнання")
        del self.playgrounds[pg_id]

    # ---------- Обладнання: CRUD ----------
    def add_equipment(self, playground_id: int, name: str, category: str,
                      install_year: int, condition: int = 5) -> Equipment:
        self.get_playground(playground_id)
        if not isinstance(install_year, int) or not 1950 <= install_year <= date.today().year:
            raise ValidationError("Некоректний рік встановлення")
        eq = Equipment(self._next_id("eq"), playground_id, _require_text(name, "назва"),
                       _require_text(category, "категорія"), install_year,
                       _check_condition(condition))
        self.equipment[eq.id] = eq
        return eq

    def get_equipment(self, eq_id: int) -> Equipment:
        if eq_id not in self.equipment:
            raise ValidationError(f"Обладнання #{eq_id} не знайдено")
        return self.equipment[eq_id]

    def list_equipment(self) -> List[Equipment]:
        return sorted(self.equipment.values(), key=lambda e: e.id)

    def update_equipment(self, eq_id: int, name: Optional[str] = None,
                         category: Optional[str] = None,
                         playground_id: Optional[int] = None) -> Equipment:
        eq = self.get_equipment(eq_id)
        self._ensure_not_decommissioned(eq)
        if name is not None:
            eq.name = _require_text(name, "назва")
        if category is not None:
            eq.category = _require_text(category, "категорія")
        if playground_id is not None:
            eq.playground_id = self.get_playground(playground_id).id
        return eq

    def delete_equipment(self, eq_id: int) -> None:
        eq = self.get_equipment(eq_id)
        if eq.status in (EquipmentStatus.FAULTY, EquipmentStatus.UNDER_REPAIR):
            raise BusinessRuleError("Не можна видалити несправне обладнання або обладнання на ремонті")
        del self.equipment[eq_id]
        # разом з обладнанням прибираємо історію несправностей і ремонтів
        self.faults = {k: f for k, f in self.faults.items() if f.equipment_id != eq_id}
        self.repairs = {k: r for k, r in self.repairs.items() if r.equipment_id != eq_id}

    # ---------- Технічний стан ----------
    def inspect_equipment(self, eq_id: int, condition: int,
                          when: Optional[date] = None) -> Equipment:
        eq = self.get_equipment(eq_id)
        self._ensure_not_decommissioned(eq)
        eq.condition = _check_condition(condition)
        eq.last_inspection = when or date.today()
        return eq

    def decommission(self, eq_id: int) -> Equipment:
        eq = self.get_equipment(eq_id)
        eq.change_status(EquipmentStatus.DECOMMISSIONED)
        return eq

    # ---------- Несправності та ремонти ----------
    def register_fault(self, eq_id: int, description: str, severity: Severity,
                       when: Optional[date] = None) -> Fault:
        eq = self.get_equipment(eq_id)
        self._ensure_not_decommissioned(eq)
        fault = Fault(self._next_id("fault"), eq_id, _require_text(description, "опис"),
                      severity, when or date.today())
        self.faults[fault.id] = fault
        if eq.status == EquipmentStatus.ACTIVE:
            eq.change_status(EquipmentStatus.FAULTY)
        return fault

    def start_repair(self, fault_id: int, performer: str,
                     when: Optional[date] = None) -> Repair:
        fault = self._get_fault(fault_id)
        eq = self.get_equipment(fault.equipment_id)
        if fault.status != FaultStatus.OPEN:
            raise BusinessRuleError("Ремонт можна розпочати лише для відкритої несправності")
        if eq.status == EquipmentStatus.UNDER_REPAIR:
            raise BusinessRuleError("Обладнання вже перебуває на ремонті")
        eq.change_status(EquipmentStatus.UNDER_REPAIR)
        fault.status = FaultStatus.IN_REPAIR
        repair = Repair(self._next_id("repair"), fault.id, eq.id,
                        _require_text(performer, "виконавець"), when or date.today())
        self.repairs[repair.id] = repair
        return repair

    def complete_repair(self, repair_id: int, cost: float,
                        when: Optional[date] = None) -> Repair:
        repair = self._get_active_repair(repair_id)
        if cost < 0:
            raise ValidationError("Вартість ремонту не може бути від'ємною")
        repair.status = RepairStatus.COMPLETED
        repair.cost = float(cost)
        repair.finished_on = when or date.today()
        self.faults[repair.fault_id].status = FaultStatus.RESOLVED
        eq = self.equipment[repair.equipment_id]
        eq.condition = max(eq.condition, 4)  # після ремонту стан покращується
        self._refresh_status_after_repair(eq)
        return repair

    def cancel_repair(self, repair_id: int) -> Repair:
        repair = self._get_active_repair(repair_id)
        repair.status = RepairStatus.CANCELLED
        self.faults[repair.fault_id].status = FaultStatus.OPEN
        self.equipment[repair.equipment_id].change_status(EquipmentStatus.FAULTY)
        return repair

    def open_faults(self, eq_id: Optional[int] = None) -> List[Fault]:
        return [f for f in self.faults.values()
                if f.status != FaultStatus.RESOLVED and (eq_id is None or f.equipment_id == eq_id)]

    # ---------- Пошук, фільтрація, звіт ----------
    def search(self, text: str) -> List[Equipment]:
        text = _require_text(text, "запит").lower()
        return [e for e in self.list_equipment()
                if text in e.name.lower() or text in e.category.lower()]

    def filter_equipment(self, strategy: FilterStrategy) -> List[Equipment]:
        return [e for e in self.list_equipment() if strategy.matches(e)]

    def repair_cost_report(self) -> dict:
        done = [r for r in self.repairs.values() if r.status == RepairStatus.COMPLETED]
        return {"count": len(done), "total": sum(r.cost for r in done)}

    # ---------- Внутрішні допоміжні ----------
    def _refresh_status_after_repair(self, eq: Equipment) -> None:
        remaining = [f for f in self.open_faults(eq.id)]
        eq.change_status(EquipmentStatus.FAULTY if remaining else EquipmentStatus.ACTIVE)

    def _get_fault(self, fault_id: int) -> Fault:
        if fault_id not in self.faults:
            raise ValidationError(f"Несправність #{fault_id} не знайдено")
        return self.faults[fault_id]

    def _get_active_repair(self, repair_id: int) -> Repair:
        if repair_id not in self.repairs:
            raise ValidationError(f"Ремонт #{repair_id} не знайдено")
        repair = self.repairs[repair_id]
        if repair.status != RepairStatus.IN_PROGRESS:
            raise BusinessRuleError("Ремонт уже завершено або скасовано")
        return repair

    @staticmethod
    def _ensure_not_decommissioned(eq: Equipment) -> None:
        if eq.status == EquipmentStatus.DECOMMISSIONED:
            raise BusinessRuleError("Списане обладнання не можна змінювати")
