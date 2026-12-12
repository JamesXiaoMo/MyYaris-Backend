from datetime import datetime, timedelta, timezone


def test_trip_upload_list_detail_and_delete(client, car_headers, admin_headers):
    t0 = datetime(2026, 11, 22, 0, 30, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(seconds=10)
    t2 = t0 + timedelta(seconds=20)

    # Car uploads first two points
    r1 = client.post(
        "/api/v1/trips/points",
        headers=car_headers,
        json={
            "device_id": "car_p3pro",
            "trip_id": "trip_test_001",
            "points": [
                {
                    "latitude": 35.681236,
                    "longitude": 139.767125,
                    "speed_kmh": 36.0,
                    "accuracy_m": 6.0,
                    "recorded_at": t0.isoformat(),
                },
                {
                    "latitude": 35.682236,
                    "longitude": 139.767125,
                    "speed_kmh": 40.0,
                    "accuracy_m": 5.0,
                    "recorded_at": t1.isoformat(),
                },
            ],
        },
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["trip_id"] == "trip_test_001"
    assert body1["accepted"] == 2
    assert body1["point_count"] == 2
    assert body1["distance_km"] > 0.1

    # Car uploads third point to same trip
    r2 = client.post(
        "/api/v1/trips/points",
        headers=car_headers,
        json={
            "device_id": "car_p3pro",
            "trip_id": "trip_test_001",
            "points": [
                {
                    "latitude": 35.683236,
                    "longitude": 139.768125,
                    "speed_kmh": 45.0,
                    "accuracy_m": 5.0,
                    "recorded_at": t2.isoformat(),
                },
            ],
        },
    )
    assert r2.status_code == 200
    assert r2.json()["point_count"] == 3
    assert r2.json()["distance_km"] > body1["distance_km"]

    # Admin/user lists trips
    r_list = client.get("/api/v1/trips", headers=admin_headers)
    assert r_list.status_code == 200
    trips = r_list.json()["trips"]
    assert len(trips) >= 1
    assert trips[0]["trip_id"] == "trip_test_001"
    assert trips[0]["point_count"] == 3

    # Detail returns points in chronological order
    r_detail = client.get("/api/v1/trips/trip_test_001", headers=admin_headers)
    assert r_detail.status_code == 200
    detail = r_detail.json()
    assert len(detail["points"]) == 3
    assert detail["points"][0]["latitude"] == 35.681236
    assert detail["points"][2]["latitude"] == 35.683236

    # Delete trip
    r_del = client.delete("/api/v1/trips/trip_test_001", headers=admin_headers)
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] is True

    r_missing = client.get("/api/v1/trips/trip_test_001", headers=admin_headers)
    assert r_missing.status_code == 404


def test_trip_upload_rejects_other_device_for_car_token(client, car_headers):
    r = client.post(
        "/api/v1/trips/points",
        headers=car_headers,
        json={
            "device_id": "other_car_999",
            "trip_id": "trip_forbidden",
            "points": [{"latitude": 35.68, "longitude": 139.76}],
        },
    )
    assert r.status_code == 403


def test_merged_batch_replay_and_late_point_preserve_summary(client, car_headers, admin_headers):
    start = datetime.now(timezone.utc) - timedelta(hours=1)

    def sample(seconds, offset):
        return {
            "recorded_at": (start + timedelta(seconds=seconds)).isoformat(),
            "latitude": 10 + offset,
            "longitude": 15,
        }

    def upload(trip_id, points):
        result = client.post("/api/v1/trips/points", headers=car_headers,
                             json={"trip_id": trip_id, "points": points})
        assert result.status_code == 200, result.text
        return result.json()

    root_id = "trip_audit_canonical"
    upload(root_id, [sample(0, 0), sample(10, .001)])
    batch = [sample(20, .002), sample(110, .003)]
    merged = upload("trip_audit_alias", batch)
    assert merged["trip_id"] == root_id
    replay = upload("trip_audit_alias", batch)
    assert replay["trip_id"] == root_id
    assert replay["point_count"] == 4
    assert replay["accepted"] == 0

    late = upload(root_id, [sample(5, .0005)])
    assert late["point_count"] == 5
    assert late["distance_km"] == merged["distance_km"]
    detail = client.get(f"/api/v1/trips/{root_id}", headers=admin_headers).json()
    assert detail["end_lat"] == detail["points"][-1]["latitude"] == 10.003


def test_parked_fuel_history_requires_a_fuel_measurement(client, car_headers, admin_headers, db_session):
    from app.config import settings
    from app.repositories.models import ObdTelemetryLog

    device = settings.DEFAULT_CAR_DEVICE_ID
    db_session.query(ObdTelemetryLog).filter(ObdTelemetryLog.device_id == device).delete()
    db_session.commit()
    start = datetime.now(timezone.utc) - timedelta(minutes=1)

    def telemetry(seconds, speed, **fields):
        result = client.post("/api/v1/vehicle/telemetry", headers=car_headers, json={
            "device_id": device, "speed_kmh": speed,
            "recorded_at": (start + timedelta(seconds=seconds)).isoformat(), **fields,
        })
        assert result.status_code == 200, result.text

    def history():
        result = client.get("/api/v1/vehicle/fuel-history", headers=admin_headers,
                            params={"device_id": device})
        assert result.status_code == 200, result.text
        return result.json()["items"]

    telemetry(0, 45, fuel_level_liters=16)
    telemetry(10, 0)
    telemetry(20, 0)
    assert history() == []
    telemetry(30, 0, fuel_level_liters=14)
    assert len(history()) == 1
    assert history()[0]["fuel_level_liters"] == 14
    assert history()[0]["sample_count"] == 1
