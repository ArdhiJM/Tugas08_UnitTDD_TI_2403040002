"""
Modul submitEnrollment - Paket Kasus Portal KRS U8 v1.0
"""
import json


def _make_scope(student_id: str, term: str) -> str:
    return f"{student_id}:{term}"


def _compute_fingerprint(student_id: str, class_id: str, term: str) -> str:
    return json.dumps(
        {"studentId": student_id, "classId": class_id, "term": term},
        sort_keys=True,
    )


def submitEnrollment(request, ports):
    student_id = request["studentId"]
    class_id = request["classId"]
    term = request["term"]
    key = request["idempotencyKey"]

    scope = _make_scope(student_id, term)
    fingerprint = _compute_fingerprint(student_id, class_id, term)

    existing = ports.idempotency.find(scope, key)
    if existing is not None:
        if existing["fingerprint"] != fingerprint:
            return {"code": "IDEMPOTENCY_CONFLICT"}
        return dict(existing["result"])

    token = ports.idempotency.reserve(scope, key, fingerprint)
    if token == "conflict":
        return {"code": "IDEMPOTENCY_CONFLICT"}

    reservation = ports.seat.tryReserve(class_id)
    if reservation == "full" or reservation is None:
        ports.idempotency.abort(token)
        return {"code": "CLASS_FULL"}

    try:
        saved = ports.enrollment.save({
            "studentId": student_id,
            "classId": class_id,
            "term": term,
        })
    except Exception:
        ports.seat.release(reservation)
        ports.idempotency.abort(token)
        return {"code": "SAVE_FAILED"}

    result = {"code": "OK", "enrollmentId": saved["enrollmentId"]}
    ports.idempotency.complete(token, result)
    return result
