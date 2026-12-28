API Rate-Limiting Lab: OTP Bombing & Header Spoofing Defense

A hands-on Python and Flask security lab demonstrating how naive IP-based rate limiters can be bypassed via X-Forwarded-For header spoofing and IP rotation—and how to implement multi-layered, identity-aware defenses.

Project Structure

Show Code
Download diagram SVG

The Vulnerability (vuln_api.py)

In vuln_api.py, the /api/send-otp endpoint enforces a limit of 5 requests per 60 seconds, but suffers from two critical flaws:
1. Blindly Trusting X-Forwarded-For: The server reads the client IP directly from the X-Forwarded-For HTTP header (request.headers.get("X-Forwarded-For", request.remote_addr)), allowing attackers to spoof arbitrary IPs on every request.
2. IP-Only Rate Limiting: The rate limiter tracks request counts strictly by IP (ip:<client_ip>). Even without header spoofing, a distributed attack (botnet or proxy rotation) can flood a single user_id with unlimited OTP requests.

The Fix (patched_api.py)

patched_api.py implements defense-in-depth across four layers:
1. Zero Header Trust: Defaults to the actual socket address (request.remote_addr) rather than trusting client-supplied proxy headers.
2. Identity-Based Rate Limiting: Caps OTP requests per user_id (max 3 requests per 60 seconds) regardless of the originating IP (HTTP 429).
3. Behavioral Anomaly Detection: Tracks distinct IPs targeting the same user_id within a 60-second window and blocks distributed rotation attacks (HTTP 403).
4. Secondary IP Throttling: Maintains a broader per-IP threshold (max 10 requests per 60 seconds) to prevent a single source from spraying multiple user accounts (HTTP 429).

Getting Started


Prerequisites

• Python 3.8+
• flask and requests

Installation

bash
git clone <your-repo-url>
cd api-rate-limiting-lab
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Linux / macOS
source venv/bin/activate

pip install flask requests
Use code with caution.

Running the Lab


1. Test the Vulnerable API

Start the vulnerable server in Terminal 1:
bash
python vuln_api.py
Use code with caution.
In Terminal 2, run the exploit script (exploit.py):
bash
python exploit.py
Use code with caution.
Expected Result: Every request rotates a fake X-Forwarded-For header (192.0.2.1, 192.0.2.2, etc.), bypassing the 5-request limit and returning HTTP 200 on every attempt.

2. Verify the Patched API

Stop vuln_api.py (Ctrl+C) and start the hardened server in Terminal 1:
bash
python patched_api.py
Use code with caution.
In Terminal 2, run the verification test (tests/test_patched_api.py):
bash
python tests/test_patched_api.py
Use code with caution.
Expected Output:
text
Attempt 1 (X-Forwarded-For: 192.0.2.1): HTTP 200 (expected 200)
Attempt 2 (X-Forwarded-For: 192.0.2.2): HTTP 200 (expected 200)
Attempt 3 (X-Forwarded-For: 192.0.2.3): HTTP 200 (expected 200)
Attempt 4 (X-Forwarded-For: 192.0.2.4): HTTP 429 (expected 429)
The account-level limit blocked the fourth request despite the changing X-Forwarded-For values.
Use code with caution.

Production Considerations

• Replace the in-memory rate_store and ip_tracker dictionaries with a distributed, atomic store such as Redis (INCR + EXPIRE or Lua scripts).
• If deployed behind a trusted reverse proxy (e.g., Nginx, Cloudflare, AWS ALB), use Werkzeug's ProxyFix or strictly parse only the rightmost untrusted IP appended by your edge proxy.

Disclaimer

This project is intended strictly for educational purposes and local security testing against loopback (127.0.0.1) environments.
