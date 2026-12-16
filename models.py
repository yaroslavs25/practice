"""Класи предметної області: майданчик, обладнання, несправність, ремонт."""
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional


class ValidationError(Exception):
    """Некоректні вхідні дані."""


class BusinessRuleError(Exception):
    """Порушення бізнес-правила."""


class InvalidTransitionError(BusinessRuleError):
    """Недопустимий перехід між статусами."""


class EquipmentStatus(Enum):
    ACTIVE = "Справне"
    FAULTY = "Несправне"
    UNDER_REPAIR = "На ремонті"
    DECOMMISSIONED = "Списане"


# Допустимі переходи між статусами обладнання (State Machine)
ALLOWED_TRANSITIONS = {
    EquipmentStatus.ACTIVE: {EquipmentStatus.FAULTY, EquipmentStatus.DECOMMISSIONED},
    EquipmentStatus.FAULTY: {EquipmentStatus.UNDER_REPAIR, EquipmentStatus.DECOMMISSIONED},
    EquipmentStatus.UNDER_REPAIR: {EquipmentStatus.ACTIVE, EquipmentStatus.FAULTY},
    EquipmentStatus.DECOMMISSIONED: set(),
}


class Severity(Enum):
    LOW = "Низька"
    MEDIUM = "Середня"
    HIGH = "Критична"


class FaultStatus(Enum):
    OPEN = "Відкрита"
    IN_REPAIR = "У ремонті"
    RESOLVED = "Усунена"


class RepairStatus(Enum):
    IN_PROGRESS = "Виконується"
    COMPLETED = "Завершено"
    CANCELLED = "Скасовано"


@dataclass
class Playground:
    id: int
    name: str
    address: str
    kind: str  # напр. "Футбольний", "Дитячий", "Воркаут"

    def __str__(self) -> str:
        return f"[{self.id}] {self.name} ({self.kind}), {self.address}"


@dataclass
class Equipment:
    id: int
    playground_id: int
    name: str
    category: str
    install_year: int
    condition: int = 5  # технічний стан: 1 (аварійний) .. 5 (відмінний)
    status: EquipmentStatus = EquipmentStatus.ACTIVE
    last_inspection: Optional[date] = None

    def change_status(self, new_status: EquipmentStatus) -> None:
        """Змінює статус, якщо перехід дозволений."""
        if new_status == self.status:
            return
        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidTransitionError(
                f"Перехід «{self.status.value}» → «{new_status.value}» заборонено")
        self.status = new_status

    def __str__(self) -> str:
        insp = self.last_inspection.isoformat() if self.last_inspection else "—"
        return (f"[{self.id}] {self.name} | {self.category} | майданчик #{self.playground_id} | "
                f"{self.install_year} р. | стан {self.condition}/5 | "
                f"{self.status.value} | огляд: {insp}")


@dataclass
class Fault:
    id: int
    equipment_id: int
    description: str
    severity: Severity
    reported_on: date
    status: FaultStatus = FaultStatus.OPEN

    def __str__(self) -> str:
        return (f"[{self.id}] обл.#{self.equipment_id} | {self.description} | "
                f"{self.severity.value} | {self.reported_on} | {self.status.value}")


@dataclass
class Repair:
    id: int
    fault_id: int
    equipment_id: int
    performer: str
    started_on: date
    status: RepairStatus = RepairStatus.IN_PROGRESS
    finished_on: Optional[date] = None
    cost: float = 0.0

    def __str__(self) -> str:
        return (f"[{self.id}] несправність #{self.fault_id} | {self.performer} | "
                f"з {self.started_on} | {self.status.value} | вартість {self.cost:.2f} грн")
