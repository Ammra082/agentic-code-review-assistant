"""
Benchmark seeded repository — sample_module.py

Contains:
- Undocumented functions (to test docstring generation)
- Seeded bug patterns (to test rule detection)
- Intentional code quality issues
"""

# ── Undocumented functions ────────────────────────────────────────────────────

def calculate_total(prices, discount=0):
    total = sum(prices)
    if discount > 0:
        total = total * (1 - discount / 100)
    return total


def fetch_user_data(user_id):
    import requests
    response = requests.get(f"https://api.example.com/users/{user_id}")
    return response.json()


class DataProcessor:

    def __init__(self, data):
        self.data = data
        self._cache = {}

    def process(self, filter_fn=None):
        if filter_fn:
            return [item for item in self.data if filter_fn(item)]
        return self.data

    def aggregate(self, key):
        result = {}
        for item in self.data:
            val = item.get(key)
            if val not in result:
                result[val] = 0
            result[val] += 1
        return result

    async def fetch_and_process(self, url):
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                data = await resp.json()
                return self.process(data)


# ── Seeded Bug Patterns ───────────────────────────────────────────────────────

def risky_operation(data):
    try:
        result = int(data) * 2
        return result
    except:  # BUG: bare except
        return None


def append_items(items=[]):  # BUG: mutable default argument
    items.append("new")
    return items


def check_value(x):
    if x == None:  # BUG: comparison with None using ==
        return "empty"
    return x


# Hardcoded secret (BUG: hardcoded_secret)
API_KEY = "sk-prod-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0"


def debug_function(value):
    print(f"DEBUG: processing {value}")  # BUG: debug print
    result = value * 2
    return result


def load_config(path):
    try:
        with open(path) as f:
            return f.read()
    except Exception:
        pass  # BUG: swallowed exception


def validate_input(user_input):
    assert len(user_input) > 0, "Input cannot be empty"  # BUG: assert in production
    return user_input.strip()


# ── Weak README content ───────────────────────────────────────────────────────
# (The benchmark seeded_repo/README.md is intentionally weak)
