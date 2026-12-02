"""Local JSON account and assessment history store (same simple structure as original)."""
import hashlib, hmac, json, os, random, re
from datetime import datetime, timedelta
from nutrition import assess

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "app_data")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
HIST_FILE = os.path.join(DATA_DIR, "history.json")
DEFAULT_USER = "admin"
DEFAULT_PASS = "admin123"


def _read(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return default


def _write(path, data):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, indent=2)
        os.replace(tmp, path)
        return True
    except Exception: return False


def hash_pw(password, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()
    return f"{salt}${h}"


def _verify(password, stored):
    try:
        salt = stored.split("$")[0]
        return hmac.compare_digest(hash_pw(password, salt), stored)
    except Exception: return False


def get_users():
    users = _read(USERS_FILE, None)
    if not users:
        users = {DEFAULT_USER: {"name": "Administrator", "pw": hash_pw(DEFAULT_PASS)}}
        _write(USERS_FILE, users)
    return users


def check_login(username, password):
    u = get_users().get((username or "").strip().lower())
    if u and _verify(password or "", u["pw"]): return u["name"]
    return None


def create_user(username, name, password, confirm):
    username = (username or "").strip().lower(); name = (name or "").strip() or username
    if not re.fullmatch(r"[a-z0-9_.-]{3,20}", username): return False, "Username must be 3-20 characters: letters, numbers, . _ -"
    if len(password or "") < 6: return False, "Password must be at least 6 characters."
    if password != confirm: return False, "Passwords do not match."
    users = get_users()
    if username in users: return False, "That username is already taken."
    users[username] = {"name": name, "pw": hash_pw(password)}
    if not _write(USERS_FILE, users): return False, "Could not save the account (folder is read-only)."
    return True, "Account created."


def _all():
    data = _read(HIST_FILE, [])
    return data if isinstance(data, list) else []


def user_records(user): return [r for r in _all() if r.get("user") == user]

def add_records(records): return _write(HIST_FILE, _all() + list(records))

def clear_records(user, only_sample=False):
    keep = [r for r in _all() if not (r.get("user") == user and (r.get("sample") or not only_sample))]
    return _write(HIST_FILE, keep)


def make_record(user, name, gender, age_months, weight, height, result, sample=False, ts=None):
    return {"user": user, "ts": (ts or datetime.now()).isoformat(timespec="minutes"),
            "name": name or "-", "gender": gender, "age_months": int(age_months),
            "weight": float(weight), "height": float(height),
            "bmi": round(float(result["metrics"]["BMI"]), 1),
            "category": result["category"], "severity": result["severity"], "sample": sample}


_BMI = {"child": {"Normal": (15.0, 17.5), "Undernutrition": (11.5, 13.2), "Overnutrition": (18.5, 21.0)},
        "teen": {"Normal": (15.5, 20.0), "Undernutrition": (12.0, 14.0), "Overnutrition": (23.0, 28.0)},
        "adult": {"Normal": (19.0, 24.0), "Undernutrition": (15.0, 18.3), "Overnutrition": (26.0, 33.0)}}


def make_samples(user, n=48, seed=11):
    """Create demo-only sample rows using the same assessment functions."""
    rng = random.Random(seed); now = datetime.now(); out=[]; tries=0
    while len(out) < n and tries < 800:
        tries += 1
        gender = rng.choice(["Male", "Female"]); sex = "boys" if gender == "Male" else "girls"
        group = rng.choices(["child", "teen", "adult"], [0.25, 0.25, 0.5])[0]
        if group == "child":
            age = rng.randint(6, 59); height = 50 + 0.9 * age + rng.uniform(-3, 3)
        elif group == "teen":
            age = rng.randint(61, 228); height = 105 + (age - 60) / 168 * 62 + rng.uniform(-5, 5)
        else:
            age = rng.randint(229, 780); height = rng.gauss(172 if gender == "Male" else 159, 6)
        want = rng.choices(["Normal", "Undernutrition", "Overnutrition"], [0.55, 0.27, 0.18])[0]
        lo, hi = _BMI[group][want]
        weight = round(rng.uniform(lo, hi) * (height / 100) ** 2, 1); height = round(height, 1)
        try: res = assess(sex, age, weight, height)
        except (FileNotFoundError, RuntimeError, ValueError): continue
        when = now - timedelta(days=rng.randint(0, 13), hours=rng.randint(0, 11), minutes=rng.randint(0, 59))
        out.append(make_record(user, f"Sample {len(out)+1:03d}", gender, age, weight, height, res, sample=True, ts=when))
    out.sort(key=lambda r:r["ts"])
    return out
