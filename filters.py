"""Патерн Strategy: взаємозамінні стратегії фільтрації обладнання."""
from abc import ABC, abstractmethod
from models import Equipment, EquipmentStatus


class FilterStrategy(ABC):
    @abstractmethod
    def matches(self, item: Equipment) -> bool: ...


class ByStatus(FilterStrategy):
    def __init__(self, status: EquipmentStatus):
        self.status = status

    def matches(self, item): return item.status == self.status


class ByCategory(FilterStrategy):
    def __init__(self, category: str):
        self.category = category.strip().lower()

    def matches(self, item): return item.category.lower() == self.category


class ByPlayground(FilterStrategy):
    def __init__(self, playground_id: int):
        self.playground_id = playground_id

    def matches(self, item): return item.playground_id == self.playground_id


class ByMaxCondition(FilterStrategy):
    """Обладнання зі станом не вищим за заданий (для планування ремонтів)."""
    def __init__(self, max_condition: int):
        self.max_condition = max_condition

    def matches(self, item): return item.condition <= self.max_condition
