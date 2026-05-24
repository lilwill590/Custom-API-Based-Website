from flask import Flask, render_template, jsonify, request
import requests

app = Flask(__name__)

BASE_URL = "https://api.openf1.org/v1"


def of1_get(endpoint, params=None):
    """HTTP GET to the OpenF1 REST API via the requests library."""
    try:
        resp = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}


def bad(msg, code=400):
    return jsonify({"error": msg}), code


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/api/sessions", methods=["GET"])
def get_sessions():
    year = request.args.get("year", 2025, type=int)
    data = of1_get("sessions", {"year": year})
    if isinstance(data, list):
        data = sorted(data, key=lambda x: x.get("date_start", ""), reverse=True)[:6]
    return jsonify(data)


@app.route("/api/sessions/search", methods=["POST"])
def search_sessions():
    body = request.get_json(silent=True) or {}
    year    = body.get("year", 2025)
    country = (body.get("country") or "").lower().strip()
    stype   = (body.get("type")    or "").lower().strip()

    data = of1_get("sessions", {"year": year})
    if not isinstance(data, list):
        return jsonify(data)

    if country:
        data = [s for s in data if country in (s.get("country_name") or "").lower()]
    if stype:
        data = [s for s in data if stype in (s.get("session_type") or "").lower()]

    data = sorted(data, key=lambda x: x.get("date_start", ""), reverse=True)
    return jsonify(data)


@app.route("/api/drivers/<int:session_key>", methods=["GET"])
def get_drivers(session_key):
    data = of1_get("drivers", {"session_key": session_key})
    return jsonify(data)


@app.route("/api/drivers/<int:session_key>/filter", methods=["POST"])
def filter_drivers(session_key):
    body    = request.get_json(silent=True) or {}
    team    = (body.get("team") or "").lower().strip()
    numbers = body.get("numbers")

    data = of1_get("drivers", {"session_key": session_key})
    if not isinstance(data, list):
        return jsonify(data)

    if team:
        data = [d for d in data if team in (d.get("team_name") or "").lower()]
    if numbers:
        data = [d for d in data if d.get("driver_number") in numbers]

    return jsonify(data)


@app.route("/api/position/<int:session_key>", methods=["GET"])
def get_position(session_key):
    data = of1_get("position", {"session_key": session_key})
    if isinstance(data, list):
        seen = {}
        for entry in data:
            d = entry.get("driver_number")
            if d not in seen:
                seen[d] = entry
        data = sorted(seen.values(), key=lambda x: x.get("position", 99))
    return jsonify(data)


@app.route("/api/weather/<int:session_key>", methods=["GET"])
def get_weather(session_key):
    data = of1_get("weather", {"session_key": session_key})
    if isinstance(data, list) and data:
        data = data[-1]
    return jsonify(data)


@app.route("/api/pit/<int:session_key>", methods=["GET"])
def get_pit(session_key):
    data = of1_get("pit", {"session_key": session_key})
    return jsonify(data)


@app.route("/api/pit/<int:session_key>/fastest", methods=["POST"])
def fastest_pit(session_key):
    body  = request.get_json(silent=True) or {}
    top_n = body.get("top_n", 5)
    if not isinstance(top_n, int) or top_n < 1:
        return bad("top_n must be a positive integer")

    data = of1_get("pit", {"session_key": session_key})
    if not isinstance(data, list):
        return jsonify(data)

    valid = [p for p in data if p.get("pit_duration") is not None]
    fastest = sorted(valid, key=lambda p: p["pit_duration"])[:top_n]
    return jsonify(fastest)


@app.route("/api/stints/<int:session_key>", methods=["GET"])
def get_stints(session_key):
    data = of1_get("stints", {"session_key": session_key})
    return jsonify(data)


@app.route("/api/stints/<int:session_key>/filter", methods=["POST"])
def filter_stints(session_key):
    body      = request.get_json(silent=True) or {}
    compounds = [c.upper() for c in (body.get("compounds") or [])]

    data = of1_get("stints", {"session_key": session_key})
    if not isinstance(data, list):
        return jsonify(data)

    if compounds:
        data = [s for s in data if (s.get("compound") or "").upper() in compounds]

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=False)
