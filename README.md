# 🛡️ API Rate-Limiting Lab: OTP Bombing & Header Spoofing Defense

A hands-on Python and Flask security lab demonstrating how naive IP-based rate limiters are bypassed via `X-Forwarded-For` header spoofing and IP rotation—and how to engineer multi-layered, identity-aware defenses against OTP bombing.

## 📋 Table of Contents

- [Overview](#-overview)
- [Project Structure](#-project-structure)
- [Vulnerability vs. Defense Comparison](#️-vulnerability-vs-defense-comparison)
- [API Specification](#-api-specification)
- [Installation & Setup](#️-installation--setup)
- [Running the Lab](#-running-the-lab)
- [Production Hardening Notes](#️-production-hardening-notes)
- [Disclaimer](#️-disclaimer)

## 🔍 Overview

Many web applications protect sensitive endpoints like `/api/send-otp` using simple IP-based rate limits. However, if the backend trusts client-controlled headers like `X-Forwarded-For` or fails to track request volume per user identity, attackers can easily rotate spoofed IPs to flood a victim's inbox or phone with unlimited OTP messages.

This lab provides:
1. A **vulnerable Flask server** (`vuln_api.py`) exhibiting both flaws.
2. A **hardened Flask server** (`patched_api.py`) implementing defense-in-depth.
3. **Automated exploit and verification scripts** (`exploit.py` and `tests/test_patched_api.py`) restricted strictly to `127.0.0.1` loopback testing.

## 📂 Project Structure

```text
api-rate-limiting-lab/
├── vuln_api.py                 # Vulnerable API (IP-only rate limit + header trust)
├── patched_api.py              # Hardened API (Identity + behavioral + IP rate limiting)
├── exploit.py                  # Simulates rotating X-Forwarded-For IP headers
├── tests/
│   └── test_patched_api.py     # Automated test verifying HTTP 429 block on 4th attempt
└── README.md                   # Project documentation
```

## ⚖️ Vulnerability vs. Defense Comparison

| Security Control | `vuln_api.py` (Vulnerable) | `patched_api.py` (Hardened) |
| :--- | :--- | :--- |
| **Client IP Source** | Blindly trusts `X-Forwarded-For` header | Defaults to socket IP (`request.remote_addr`) |
| **Account-Level Limit** | ❌ None | ✅ Max 3 requests / 60s per `user_id` (`HTTP 429`) |
| **Distributed Attack Check** | ❌ None | ✅ Blocks if >3 distinct IPs hit one user in 60s (`HTTP 403`) |
| **IP-Level Limit** | Max 5 requests / 60s per spoofable IP | Secondary cap of 10 requests / 60s per IP (`HTTP 429`) |

## 🔌 API Specification

### `POST /api/send-otp`

Simulates triggering an OTP dispatch for a target user account.

**Request Headers:**
```http
Content-Type: application/json
X-Forwarded-For: 192.0.2.1
```

**Request Body:**
```json
{
  "user_id": "user@example.invalid"
}
```

**Responses:**
- `200 OK` — OTP dispatched (`{"status": "OTP sent", "target_user": "..."}`).
- `400 Bad Request` — Missing `user_id` in JSON payload.
- `403 Forbidden` — Distributed IP rotation anomaly detected on a single target account.
- `429 Too Many Requests` — Account-level or IP-level rate limit exceeded.

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.8 or higher
- `pip`

### 1. Clone and Navigate
```bash
git clone <your-repository-url>
cd api-rate-limiting-lab
```

### 2. Create a Virtual Environment & Install Dependencies

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install flask requests
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install flask requests
```

## 🚀 Running the Lab

### Step 1: Exploit the Vulnerable API

1. Start `vuln_api.py` in your first terminal:
   ```bash
   python vuln_api.py
   ```
2. In a second terminal (with `venv` activated), run `exploit.py`:
   ```bash
   python exploit.py
   ```
3. **Observed Behavior:** Each request sends a rotating `X-Forwarded-For` header (`192.0.2.1`, `192.0.2.2`, etc.). Because `vuln_api.py` keys its rate limit solely on that header, every attempt bypasses the 5-request cap and returns `HTTP 200`.

### Step 2: Verify the Patched API

1. Stop `vuln_api.py` (`Ctrl + C`) and start `patched_api.py`:
   ```bash
   python patched_api.py
   ```
2. Run the verification test suite in your second terminal:
   ```bash
   python tests/test_patched_api.py
   ```
3. **Expected Output:**
   ```text
   Attempt 1 (X-Forwarded-For: 192.0.2.1): HTTP 200 (expected 200)
   Attempt 2 (X-Forwarded-For: 192.0.2.2): HTTP 200 (expected 200)
   Attempt 3 (X-Forwarded-For: 192.0.2.3): HTTP 200 (expected 200)
   Attempt 4 (X-Forwarded-For: 192.0.2.4): HTTP 429 (expected 429)
   The account-level limit blocked the fourth request despite the changing X-Forwarded-For values.
   ```

## 🏗️ Production Hardening Notes

When adapting this pattern for production environments:
- **Use Distributed Storage:** Replace the in-memory `rate_store` and `ip_tracker` dictionaries with Redis using atomic operations (`INCR` + `EXPIRE` or Lua scripts) so limits persist across multiple worker processes and containers.
- **Trusted Proxy Parsing:** If running behind Nginx, Cloudflare, or AWS ALB, configure Werkzeug's `ProxyFix` with an explicit `x_for` hop count so only headers appended by your trusted edge proxy are evaluated.
- **Progressive Backoff & CAPTCHA:** Pair hard rate limits with exponential cooldown timers or step-up challenges (e.g., CAPTCHA) before locking legitimate users out completely.

## ⚠️ Disclaimer

This repository is created strictly for educational and defensive security research purposes. The included test scripts enforce a loopback check (`127.0.0.1`) and must never be used against external or unauthorized systems.
