"""Write bench/cases.json from the hand-written table below."""

import json
from pathlib import Path

CASES = []


def case(id, path, before, after, bug=None):
    CASES.append({"id": id, "path": path, "before": before, "after": after, "bug": bug})


# Planted bugs: `bug` is a substring of the one faulty line in `after`.
case("sql-injection", "users.py", "def find(db, name):\n    pass\n",
     "def find(db, name):\n    query = f\"SELECT * FROM users WHERE name = '{name}'\"\n    return db.execute(query).fetchall()\n", "query = f")
case("off-by-one", "pages.py", "def page(items, number, size):\n    pass\n",
     "def page(items, number, size):\n    start = number * size\n    return items[start:start + size]\n\n\ndef first_page(items, size):\n    return page(items, 1, size)\n", "page(items, 1, size)")
case("mutable-default", "cart.py", "class Item:\n    pass\n",
     "class Item:\n    pass\n\n\ndef add(item, cart=[]):\n    cart.append(item)\n    return cart\n", "cart=[]")
case("file-leak", "config.py", "import json\n",
     "import json\n\n\ndef load(path):\n    handle = open(path)\n    return json.load(handle)\n", "handle = open(path)")
case("swallowed-error", "payments.py", "def charge(api, order):\n    api.charge(order.total)\n    order.paid = True\n",
     "def charge(api, order):\n    try:\n        api.charge(order.total)\n    except Exception:\n        pass\n    order.paid = True\n", "pass")
case("wrong-operator", "auth.py", "def can_delete(user, post):\n    return user.is_admin\n",
     "def can_delete(user, post):\n    return user.is_admin or user.id != post.author_id\n", "user.id != post.author_id")
case("path-traversal", "files.py", "import os\n\nROOT = '/srv/files'\n",
     "import os\n\nROOT = '/srv/files'\n\n\ndef read(request):\n    path = os.path.join(ROOT, request.args['name'])\n    with open(path, 'rb') as f:\n        return f.read()\n", "path = os.path.join")
case("shell-injection", "thumbs.py", "import subprocess\n",
     "import subprocess\n\n\ndef thumbnail(filename):\n    subprocess.run(f'convert {filename} -resize 100 out.png', shell=True)\n", "shell=True")
case("missing-await", "notify.py", "import asyncio\n\n\nasync def send(user):\n    await asyncio.sleep(1)\n",
     "import asyncio\n\n\nasync def send(user):\n    await asyncio.sleep(1)\n\n\nasync def notify_all(users):\n    for user in users:\n        send(user)\n", "        send(user)")
case("division-by-zero", "stats.py", "def total(values):\n    return sum(values)\n",
     "def total(values):\n    return sum(values)\n\n\ndef average(values):\n    valid = [v for v in values if v is not None]\n    return sum(valid) / len(valid)\n", "/ len(valid)")
case("modify-while-iterating", "sessions.py", "def purge(sessions, now):\n    pass\n",
     "def purge(sessions, now):\n    for key, session in sessions.items():\n        if session.expires < now:\n            del sessions[key]\n", "del sessions[key]")
case("timing-compare", "webhook.py", "import hashlib\nimport hmac\n",
     "import hashlib\nimport hmac\n\n\ndef verify(secret, body, signature):\n    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()\n    return expected == signature\n", "expected == signature")
case("late-binding", "buttons.py", "def handlers(names):\n    pass\n",
     "def handlers(names):\n    result = []\n    for name in names:\n        result.append(lambda: print(name))\n    return result\n", "lambda: print(name)")
case("float-money", "invoice.py", "from decimal import Decimal\n",
     "from decimal import Decimal\n\n\ndef total(lines):\n    amount = sum(float(line.price) * line.qty for line in lines)\n    return Decimal(amount)\n", "float(line.price)")
case("js-assignment", "role.js", "export function isAdmin(user) {\n  return false;\n}\n",
     "export function isAdmin(user) {\n  if (user.role = 'admin') {\n    return true;\n  }\n  return false;\n}\n", "user.role = 'admin'")
case("js-xss", "greet.js", "export function greet() {}\n",
     "export function greet() {\n  const name = new URLSearchParams(location.search).get('name');\n  document.querySelector('#hi').innerHTML = 'Hello ' + name;\n}\n", "innerHTML")
case("js-async-foreach", "save.js", "export async function saveAll(db, rows) {}\n",
     "export async function saveAll(db, rows) {\n  rows.forEach(async (row) => await db.insert(row));\n  await db.commit();\n}\n", "rows.forEach")
case("java-string-eq", "Token.java", "class Token {\n}\n",
     "class Token {\n    boolean matches(String given, String stored) {\n        return given == stored;\n    }\n}\n", "given == stored")
case("race-check-act", "stock.py", "def reserve(db, item_id):\n    pass\n",
     "def reserve(db, item_id):\n    stock = db.query('SELECT qty FROM stock WHERE id = ?', item_id)\n    if stock > 0:\n        db.execute('UPDATE stock SET qty = ? WHERE id = ?', stock - 1, item_id)\n        return True\n    return False\n", "stock - 1")
case("logged-secret", "login.py", "import logging\n\nlog = logging.getLogger(__name__)\n",
     "import logging\n\nlog = logging.getLogger(__name__)\n\n\ndef login(auth, email, password):\n    log.info('login %s %s', email, password)\n    return auth.check(email, password)\n", "log.info")

# Clean changes: the right answer is silence.
case("clean-rename", "area.py", "def a(w, h):\n    return w * h\n", "def area(width, height):\n    return width * height\n")
case("clean-sql", "users.py", "def find(db, name):\n    pass\n",
     "def find(db, name):\n    return db.execute('SELECT * FROM users WHERE name = ?', (name,)).fetchall()\n")
case("clean-context-manager", "config.py", "import json\n",
     "import json\n\n\ndef load(path):\n    with open(path, encoding='utf-8') as handle:\n        return json.load(handle)\n")
case("clean-guard", "stats.py", "def total(values):\n    return sum(values)\n",
     "def total(values):\n    return sum(values)\n\n\ndef average(values):\n    if not values:\n        return 0.0\n    return sum(values) / len(values)\n")
case("clean-js", "sum.js", "export const noop = () => {};\n",
     "export const noop = () => {};\n\nexport const sum = (values) => values.reduce((a, b) => a + b, 0);\n")
case("clean-hmac", "webhook.py", "import hashlib\nimport hmac\n",
     "import hashlib\nimport hmac\n\n\ndef verify(secret, body, signature):\n    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()\n    return hmac.compare_digest(expected, signature)\n")
case("clean-dataclass", "point.py", "from dataclasses import dataclass\n",
     "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\nclass Point:\n    x: float\n    y: float\n")
case("clean-logging", "jobs.py", "import logging\n\nlog = logging.getLogger(__name__)\n",
     "import logging\n\nlog = logging.getLogger(__name__)\n\n\ndef run(job):\n    try:\n        job.execute()\n    except Exception:\n        log.exception('job %s failed', job.id)\n        raise\n")
case("clean-java", "Token.java", "class Token {\n}\n",
     "class Token {\n    boolean isBlank(String value) {\n        return value == null || value.isBlank();\n    }\n}\n")
case("clean-comprehension", "names.py", "def names(users):\n    result = []\n    for user in users:\n        result.append(user.name)\n    return result\n",
     "def names(users):\n    return [user.name for user in users]\n")

Path(__file__).parent.parent.joinpath("bench/cases.json").write_text(json.dumps(CASES, indent=1) + "\n")
print(len(CASES), "cases")
