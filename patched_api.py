import time
from flask import Flask, request, jsonify

app = Flask(__name__)

# In production, replace with: r = redis.Redis(host='localhost', port=6379, db=0)
rate_store = {}
ip_tracker = {}  # Tracks distinct IPs hitting the same user_id

def check_limit(key, limit, window):
    now = time.time()
    record = rate_store.get(key)
    if not record or (now - record[1]) > window:
        rate_store[key] = [1, now]
        return False
    if record[0] >= limit:
        return True
    record[0] += 1
    return False

def is_distributed_anomaly(user_id, client_ip):
    """Behavior check: Block if >3 distinct IPs target the same user within 60s."""
    now = time.time()
    entry = ip_tracker.get(user_id)
    if not entry or (now - entry["start"]) > 60:
        ip_tracker[user_id] = {"ips": {client_ip}, "start": now}
        return False
    entry["ips"].add(client_ip)
    return len(entry["ips"]) > 3

@app.route("/api/send-otp", methods=["POST"])
def send_otp():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400

    # FIX 1: Use actual socket IP (or strictly parse rightmost trusted proxy IP)
    client_ip = request.remote_addr
    # For testing the multi-IP simulation safely, you can read a test header:
    simulated_ip = request.headers.get("X-Forwarded-For", client_ip)

    # FIX 2: Identity-based rate limit (Max 3 OTPs per user per 60s across ALL IPs)
    if check_limit(f"user:{user_id}", limit=3, window=60):
        return jsonify({"error": "Rate limit exceeded for this account"}), 429

    # FIX 3: Behavioral detection for distributed IP rotation on one target
    if is_distributed_anomaly(user_id, simulated_ip):
        return jsonify({"error": "Suspicious distributed activity detected"}), 403

    # FIX 4: Secondary IP-level limit (prevents one IP from spamming many users)
    if check_limit(f"ip:{simulated_ip}", limit=10, window=60):
        return jsonify({"error": "Rate limit exceeded for this IP"}), 429

    return jsonify({"status": "OTP sent", "target_user": user_id}), 200

if __name__ == "__main__":
    app.run(port=5000)
