import time
from flask import Flask, request, jsonify

app = Flask(__name__)

#siumulated Redis store: {key:[count,window_start_timestamp]}
rate_store={}
LIMIT=5 #MAX 5 request
WINDOW=60 #per 60 sec

def is_rate_limited(key):
    now = time.time()
    record = rate_store.get(key)

    if not record or (now - record[1])> WINDOW:
        rate_store[key]=[1,now]
        return False

    if record[0] >= LIMIT:
        return True

    record[0] += 1
    return False

@app.route("/api/send-otp",methods=["POST"])
def sendd_otp():
    data = request.get_json() or {}
    user_id =data.get("user_id","unknown")

    #VULNERABILITY 1 : Rate-Limiting strictly by IPaddress
    #VULNERABILITY 2: Blindly trusting X-Forwarded-For header
    
    client_ip= request.headers.get("X-Forwarded-For", request.remote_addr)

    if is_rate_limited(f"ip:{client_ip}"):
        return jsonify({"error":"Too many request from this ip"}),429

    return jsonify({"status":"OTP sent",
                    "target_user":user_id,
                    "deleted_ip":client_ip}),200

if __name__ =="__main__":
    app.run(port=5000)

