import os
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify
from flask_cors import CORS
from google_play_scraper import app as play_app

app = Flask(__name__)
allowed = os.getenv("ALLOWED_ORIGINS", "*")
CORS(app, origins="*" if allowed == "*" else [x.strip() for x in allowed.split(",") if x.strip()])

VERSION_ENDPOINT = "https://version.ggwhitehawk.com/live/ver.php"

@app.get("/health")
def health():
    return jsonify(status="ok", service="SALAYTA version checker")

@app.get("/api/version")
def version():
    try:
        store_data = play_app("com.dts.freefireth", lang="fr", country="CA")
        store_version = store_data.get("version")
        if not store_version:
            return jsonify(error="لم يتم العثور على إصدار اللعبة في Google Play"), 502

        params = {
            "version": store_version,
            "lang": "en",
            "device": "android",
            "channel": "android",
            "appsttore": "googleplay",
            "region": "en",
            "whitelist_version": "1.3.0",
            "whitelist_sp_version": "1.0.0",
            "device_name": "google G011A",
            "device_CPU": "ARMv7 VFPv3 NEON VMH",
            "device_GPU": "Adreno (TM) 640",
            "device_mem": "1993",
        }
        response = requests.get(VERSION_ENDPOINT, params=params, timeout=15)
        response.raise_for_status()
        payload = response.json()
        return jsonify(
            store_version=store_version,
            server_url=payload.get("server_url"),
            latest_release_version=payload.get("latest_release_version"),
            remote_version=payload.get("remote_version"),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
    except requests.RequestException as exc:
        app.logger.warning("Version endpoint request failed: %s", exc)
        return jsonify(error="تعذر الاتصال بمصدر معلومات الإصدار"), 502
    except (ValueError, KeyError) as exc:
        app.logger.warning("Invalid version response: %s", exc)
        return jsonify(error="استجابة مصدر الإصدار غير صالحة"), 502
    except Exception:
        app.logger.exception("Unexpected version checker error")
        return jsonify(error="حدث خطأ أثناء فحص الإصدار"), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "3965")))
