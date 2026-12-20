import sys
import time
from collections import OrderedDict


def format_number(n):
    return f"{n:,}".replace(",", " ")


class Catalog:
    def __init__(self, path, delay=0.0):
        self.items = {}
        self.delay = delay
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.rstrip("\n")
                    if not line.strip():
                        continue
                    if ";" not in line:
                        continue
                    sku, name = line.split(";", 1)
                    sku = sku.strip()
                    name = name.strip()
                    if sku:
                        self.items[sku] = name
        except OSError as e:
            print(f"ошибка: {e}", file=sys.stderr)
            sys.exit(1)

    def get(self, sku):
        if self.delay > 0:
            time.sleep(self.delay)
        return self.items.get(sku)


class LRUCache:
    """LRU-кэш на хэш-таблице с цепочками (chaining)."""

    def __init__(self, capacity, buckets_count=1024):
        self.capacity = capacity
        self.buckets_count = max(1, buckets_count)
        self.buckets = [[] for _ in range(self.buckets_count)]
        self.size = 0
        self.order = []  # список ключей от старого к свежему

    def _hash(self, key):
        return hash(key) % self.buckets_count

    def _find(self, key):
        bucket = self.buckets[self._hash(key)]
        for idx, (k, v) in enumerate(bucket):
            if k == key:
                return bucket, idx, v
        return bucket, -1, None

    def get(self, key):
        bucket, idx, val = self._find(key)
        if idx == -1:
            return None
        # обновляем свежесть
        if key in self.order:
            self.order.remove(key)
        self.order.append(key)
        return val

    def put(self, key, value):
        bucket, idx, _ = self._find(key)
        if idx != -1:
            bucket[idx] = (key, value)
            if key in self.order:
                self.order.remove(key)
            self.order.append(key)
            return

        if self.capacity == 0:
            return

        if self.size >= self.capacity:
            oldest = self.order.pop(0)
            old_bucket, old_idx, _ = self._find(oldest)
            if old_idx != -1:
                old_bucket.pop(old_idx)
            self.size -= 1

        self.buckets[self._hash(key)].append((key, value))
        self.order.append(key)
        self.size += 1

    def delete(self, key):
        bucket, idx, _ = self._find(key)
        if idx == -1:
            return False
        bucket.pop(idx)
        if key in self.order:
            self.order.remove(key)
        self.size -= 1
        return True

    def items_fresh_to_old(self):
        return list(reversed(self.order))

def parse_args(argv):
    if len(argv) < 2:
        print("ошибка: не указан файл каталога", file=sys.stderr)
        sys.exit(2)

    path = None
    capacity = 1000
    delay = 0.0

    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg == "--size":
            i += 1
            if i >= len(argv):
                print("ошибка: не указано значение --size", file=sys.stderr)
                sys.exit(2)
            capacity = int(argv[i])
        elif arg == "--delay":
            i += 1
            if i >= len(argv):
                print("ошибка: не указано значение --delay", file=sys.stderr)
                sys.exit(2)
            delay = float(argv[i])
        elif arg.startswith("--size="):
            capacity = int(arg.split("=", 1)[1])
        elif arg.startswith("--delay="):
            delay = float(arg.split("=", 1)[1])
        elif arg.startswith("--"):
            print(f"ошибка: неизвестный параметр {arg}", file=sys.stderr)
            sys.exit(2)
        elif path is None:
            path = arg
        else:
            print("ошибка: лишний аргумент", file=sys.stderr)
            sys.exit(2)
        i += 1

    if path is None:
        print("ошибка: не указан файл каталога", file=sys.stderr)
        sys.exit(2)
    if capacity < 0:
        print("ошибка: --size должен быть >= 0", file=sys.stderr)
        sys.exit(2)
    if delay < 0:
        print("ошибка: --delay должен быть >= 0", file=sys.stderr)
        sys.exit(2)

    return path, capacity, delay


def main():
    path, capacity, delay = parse_args(sys.argv)
    catalog = Catalog(path, delay)
    cache = LRUCache(capacity)

    for raw_line in sys.stdin:
        line = raw_line.rstrip("\n")
        if not line.strip():
            print("ошибка: пустая команда")
            continue

        parts = line.split(" ", 1)
        cmd = parts[0]
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd == "get":
            if not arg:
                print("ошибка: пустой артикул")
                continue
            val = cache.get(arg)
            if val is not None:
                print(f'{arg}: "{val}"')
                continue
            val = catalog.get(arg)
            if val is None:
                print(f"{arg}: [товар не найден]")
            else:
                if capacity > 0:
                    cache.put(arg, val)
                print(f'{arg}: "{val}"')

        elif cmd == "put":
            if ";" not in arg:
                print("ошибка: put без значения")
                continue
            sku, val = arg.split(";", 1)
            sku = sku.strip()
            val = val.strip()
            if not sku:
                print("ошибка: пустой артикул")
                continue
            if not val:
                print("ошибка: пустое значение")
                continue
            if capacity > 0:
                cache.put(sku, val)
            print(f"{sku}: сохранено")

        elif cmd == "del":
            if not arg:
                print("ошибка: пустой артикул")
                continue
            cache.delete(arg)
            print(f"{arg}: удалено")

        elif cmd == "list":
            keys = cache.items_fresh_to_old()
            if not keys:
                print(f"Список (0 из {format_number(capacity)}): пусто")
            else:
                print(
                    f"Список ({format_number(len(keys))} из {format_number(capacity)}): "
                    + ", ".join(keys)
                )

        else:
            print(f"ошибка: неизвестная команда {cmd}")


if __name__ == "__main__":
    main()