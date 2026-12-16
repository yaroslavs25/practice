"""Консольне меню: Система обліку обладнання спортивних майданчиків."""
from filters import ByCategory, ByMaxCondition, ByPlayground, ByStatus
from models import BusinessRuleError, EquipmentStatus, Severity, ValidationError
from services import EquipmentService

MENU = """
===== ОБЛІК ОБЛАДНАННЯ СПОРТИВНИХ МАЙДАНЧИКІВ =====
 1. Додати майданчик          2. Список майданчиків     3. Видалити майданчик
 4. Додати обладнання         5. Каталог обладнання     6. Редагувати обладнання
 7. Видалити обладнання       8. Огляд (технічний стан) 9. Списати обладнання
10. Зареєструвати несправність  11. Розпочати ремонт   12. Завершити ремонт
13. Скасувати ремонт          14. Відкриті несправності
15. Пошук за назвою/категорією 16. Фільтрація          17. Звіт про витрати на ремонт
 0. Вихід"""


def ask(prompt: str) -> str:
    return input(prompt).strip()


def ask_int(prompt: str) -> int:
    try:
        return int(ask(prompt))
    except ValueError:
        raise ValidationError("Потрібно ввести ціле число")


def ask_float(prompt: str) -> float:
    try:
        return float(ask(prompt).replace(",", "."))
    except ValueError:
        raise ValidationError("Потрібно ввести число")


def show(items) -> None:
    items = list(items)
    print("\n".join(str(i) for i in items) if items else "(нічого не знайдено)")


def ask_severity() -> Severity:
    options = {"1": Severity.LOW, "2": Severity.MEDIUM, "3": Severity.HIGH}
    choice = ask("Серйозність (1-низька, 2-середня, 3-критична): ")
    if choice not in options:
        raise ValidationError("Оберіть 1, 2 або 3")
    return options[choice]


def do_filter(svc: EquipmentService) -> None:
    kind = ask("Фільтр: 1-статус, 2-категорія, 3-майданчик, 4-стан не вищий за N: ")
    if kind == "1":
        opts = list(EquipmentStatus)
        for i, s in enumerate(opts, 1):
            print(f"  {i}. {s.value}")
        idx = ask_int("Статус №: ")
        if not 1 <= idx <= len(opts):
            raise ValidationError("Немає такого статусу")
        strategy = ByStatus(opts[idx - 1])
    elif kind == "2":
        strategy = ByCategory(ask("Категорія: "))
    elif kind == "3":
        strategy = ByPlayground(ask_int("ID майданчика: "))
    elif kind == "4":
        strategy = ByMaxCondition(ask_int("Максимальний стан (1-5): "))
    else:
        raise ValidationError("Невідомий тип фільтра")
    show(svc.filter_equipment(strategy))


def build_actions(svc: EquipmentService) -> dict:
    return {
        "1": lambda: print("Додано:", svc.add_playground(ask("Назва: "), ask("Адреса: "), ask("Тип: "))),
        "2": lambda: show(svc.playgrounds.values()),
        "3": lambda: (svc.delete_playground(ask_int("ID майданчика: ")), print("Видалено.")),
        "4": lambda: print("Додано:", svc.add_equipment(
            ask_int("ID майданчика: "), ask("Назва: "), ask("Категорія: "),
            ask_int("Рік встановлення: "), ask_int("Стан (1-5): "))),
        "5": lambda: show(svc.list_equipment()),
        "6": lambda: print("Оновлено:", svc.update_equipment(
            ask_int("ID обладнання: "),
            ask("Нова назва (Enter - без змін): ") or None,
            ask("Нова категорія (Enter - без змін): ") or None)),
        "7": lambda: (svc.delete_equipment(ask_int("ID обладнання: ")), print("Видалено.")),
        "8": lambda: print("Огляд виконано:", svc.inspect_equipment(
            ask_int("ID обладнання: "), ask_int("Оцінка стану (1-5): "))),
        "9": lambda: print("Списано:", svc.decommission(ask_int("ID обладнання: "))),
        "10": lambda: print("Зареєстровано:", svc.register_fault(
            ask_int("ID обладнання: "), ask("Опис несправності: "), ask_severity())),
        "11": lambda: print("Ремонт розпочато:", svc.start_repair(
            ask_int("ID несправності: "), ask("Виконавець: "))),
        "12": lambda: print("Ремонт завершено:", svc.complete_repair(
            ask_int("ID ремонту: "), ask_float("Вартість, грн: "))),
        "13": lambda: print("Ремонт скасовано:", svc.cancel_repair(ask_int("ID ремонту: "))),
        "14": lambda: show(svc.open_faults()),
        "15": lambda: show(svc.search(ask("Пошуковий запит: "))),
        "16": lambda: do_filter(svc),
        "17": lambda: print("Звіт: {count} ремонтів, усього {total:.2f} грн".format(**svc.repair_cost_report())),
    }


def main() -> None:
    svc = EquipmentService()
    actions = build_actions(svc)
    while True:
        print(MENU)
        choice = ask("Ваш вибір: ")
        if choice == "0":
            print("Роботу завершено.")
            break
        action = actions.get(choice)
        if action is None:
            print("Помилка: невідомий пункт меню.")
            continue
        try:
            action()
        except (ValidationError, BusinessRuleError) as exc:
            print(f"Помилка: {exc}")


if __name__ == "__main__":
    main()
