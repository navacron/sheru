import random

random.seed(7)
paths = ["/", "/login", "/search", "/cart", "/api/items", "/api/orders"]
lines = []
for n in range(30000):
    time = f"{n // 3600 % 24:02d}:{n // 60 % 60:02d}:{n % 60:02d}"
    rid = f"req-{random.randrange(16**8):08x}"
    level, message = "INFO", f"GET {random.choice(paths)} 200 {random.randint(3, 90)}ms"
    if n in (4111, 9500, 21000):
        level, message = "ERROR", "GET /api/orders 500 upstream cache miss"
    if n == 17342:
        level, message = "ERROR", "POST /api/orders 500 database timeout after 30000ms"
    if n in (17343, 25000):
        level, message = "ERROR", "GET /api/items 500 database timeout after 30000ms"
    if n == 17000:
        level, message = "WARN", "database slow: query took 2900ms (timeout is 30000ms)"
    lines.append(f"2026-12-01 {time} {level} [{rid}] {message}")
open("server.log", "w").write("\n".join(lines) + "\n")
