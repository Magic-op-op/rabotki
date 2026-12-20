import re
import sys


def parse_time(t_str):
    h, m = map(int, t_str.split(":"))
    return h * 60 + m


def format_time(minutes):
    if minutes == 24 * 60:
        return "24:00"
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def main():
    # Определяем источник ввода: файл из аргумента или stdin
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            lines = f.readlines()
    else:
        lines = sys.stdin.readlines()

    trains = []

    for idx, line in enumerate(lines):
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # Разделяем по первому двоеточию: название и остальное
        if ":" not in line:
            continue
        name_part, rest = line.split(":", 1)
        name = name_part.strip()

        # Ищем два времени вида ЧЧ:ММ в остатке строки
        times = re.findall(r"\d{1,2}:\d{2}", rest)
        if len(times) < 2:
            continue

        arr_str, dep_str = times[0], times[1]
        arr = parse_time(arr_str)
        dep = parse_time(dep_str)

        # Если отправление раньше прибытия — уходит на следующие сутки
        if dep < arr:
            dep += 24 * 60

        trains.append((arr, idx, name, arr, dep_str))

    if not trains:
        print("Минимальное количество платформ: 0")
        return

    # Сортируем по времени прибытия, при равенстве — по порядку ввода
    trains.sort(key=lambda x: (x[0], x[1]))

    # Список платформ: каждая хранит время освобождения и список поездов
    platforms = []

    for arr, _, name, arr_min, dep_str in trains:
        dep_min = parse_time(dep_str)
        if dep_min < arr_min:
            dep_min += 24 * 60

        placed = False
        # Ищем свободную платформу с наименьшим номером
        for p in platforms:
            # Поезд занимает полуинтервал [прибытие, отправление)
            if p["free_at"] <= arr:
                p["free_at"] = dep_min
                p["trains"].append(f"{name} ({format_time(arr)}–{dep_str})")
                placed = True
                break

        # Если свободных нет — создаём новую
        if not placed:
            platforms.append(
                {
                    "free_at": dep_min,
                    "trains": [f"{name} ({format_time(arr)}–{dep_str})"],
                }
            )

    print(f"Минимальное количество платформ: {len(platforms)}")
    print()
    print("Распределение по платформам:")
    for i, p in enumerate(platforms, start=1):
        print(f"    Платформа {i}: {', '.join(p['trains'])}")


if __name__ == "__main__":
    main()