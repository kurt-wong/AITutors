import sys
from pathlib import Path
ROOT = Path(r"D:\Project\AITutors\DeepTutor")
sys.path.insert(0, str(ROOT))
from deeptutor.multi_user.identity import save_user
from deeptutor.services.auth import hash_password

# This deployment currently has auth disabled, but the account store must exist
# so Jojo's workspace can own durable learning records when auth is enabled.
users = __import__("deeptutor.multi_user.identity", fromlist=["load_users"]).load_users()
if "admin" not in users:
    save_user("admin", hash_password("AitutorsAdmin2026!"), role="admin", preset="standard")
if "Jojo" not in __import__("deeptutor.multi_user.identity", fromlist=["load_users"]).load_users():
    jojo = save_user("Jojo", hash_password("JojoLocal2026!"), role="user", preset="learner")
else:
    jojo = __import__("deeptutor.multi_user.identity", fromlist=["load_users"]).load_users()["Jojo"]
print({"id": jojo.get("id"), "username": "Jojo", "role": jojo.get("role"), "preset": jojo.get("preset")})
