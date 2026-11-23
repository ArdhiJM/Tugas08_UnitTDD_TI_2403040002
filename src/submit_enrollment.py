"""
Modul submitEnrollment - Paket Kasus Portal KRS U8 v1.0
"""
import json


def submitEnrollment(request, ports):
    student_id = request["studentId"]
    class_id = request["classId"]
    term = request["term"]
    key = request["idempotencyKey"]

    scope = f"{student_id}:{term}"
    fingerprint = json.dumps({"studentId": student_id, "classId": class_id, "term": term}, sort_keys=True)

    token = ports.idempotency.reserve(scope, key, fingerprint)
    ports.seat.tryReserve(class_id)
    saved = ports.enrollment.save({
        "studentId": student_id,
        "classId": class_id,
        "term": term,
    })
    result = {"code": "OK", "enrollmentId": saved["enrollmentId"]}
    ports.idempotency.complete(token, result)
    return result
