"""
In-Memory Test Doubles (Fakes, Stubs, Spies) untuk kontrak port U8 v1.0.
Mengisolasi fungsi submitEnrollment dari jaringan, waktu nyata, dan database nyata.
"""


class FakeIdempotencyPort:
    def __init__(self):
        self._completed = {}   # (scope, key) -> {"fingerprint": str, "result": dict}
        self._in_flight = {}   # token -> (scope, key, fingerprint)
        self._active_keys = set()
        self._seq = 0
        self.calls = {"find": [], "reserve": [], "complete": [], "abort": []}

    def find(self, scope, key):
        self.calls["find"].append((scope, key))
        rec = self._completed.get((scope, key))
        if rec is None:
            return None
        return {"fingerprint": rec["fingerprint"], "result": dict(rec["result"])}

    def reserve(self, scope, key, fingerprint):
        self.calls["reserve"].append((scope, key, fingerprint))
        if (scope, key) in self._completed or (scope, key) in self._active_keys:
            return "conflict"
        self._seq += 1
        token = f"TKN-{self._seq:04d}"
        self._active_keys.add((scope, key))
        self._in_flight[token] = (scope, key, fingerprint)
        return token

    def complete(self, token, result):
        self.calls["complete"].append((token, dict(result)))
        if token not in self._in_flight:
            raise ValueError(f"Unknown or already finalized token: {token}")
        scope, key, fingerprint = self._in_flight.pop(token)
        self._active_keys.discard((scope, key))
        self._completed[(scope, key)] = {
            "fingerprint": fingerprint,
            "result": dict(result),
        }

    def abort(self, token):
        self.calls["abort"].append(token)
        if token in self._in_flight:
            scope, key, _ = self._in_flight.pop(token)
            self._active_keys.discard((scope, key))

    @property
    def active_claims_count(self):
        return len(self._in_flight)

    @property
    def completed_count(self):
        return len(self._completed)


class FakeSeatPort:
    def __init__(self, initial_seats_by_class=None):
        self._seats = dict(initial_seats_by_class or {"KLS001": 5})
        self._active_reservations = {}
        self._seq = 0
        self.calls = {"tryReserve": [], "release": []}

    def set_available_seats(self, class_id, count):
        """Stub helper untuk mengatur sisa kursi kelas secara terkendali."""
        self._seats[class_id] = count

    def remaining(self, class_id):
        return self._seats.get(class_id, 0)

    def tryReserve(self, classId):
        self.calls["tryReserve"].append(classId)
        avail = self._seats.get(classId, 0)
        if avail <= 0:
            return "full"
        self._seats[classId] = avail - 1
        self._seq += 1
        res_id = f"RSV-{self._seq:04d}"
        reservation = {"reservationId": res_id, "classId": classId}
        self._active_reservations[res_id] = reservation
        return reservation

    def release(self, reservation):
        self.calls["release"].append(reservation)
        res_id = reservation["reservationId"]
        class_id = reservation["classId"]
        if res_id not in self._active_reservations:
            raise ValueError(f"Invalid or duplicate release for reservation: {res_id}")
        del self._active_reservations[res_id]
        self._seats[class_id] = self._seats.get(class_id, 0) + 1


class FakeEnrollmentPort:
    def __init__(self, fail_next_save=False):
        self.records = []
        self.fail_next_save = fail_next_save
        self._seq = 0
        self.calls = {"save": []}

    def save(self, record):
        self.calls["save"].append(dict(record))
        if self.fail_next_save:
            self.fail_next_save = False
            raise RuntimeError("SIMULATED_ENROLLMENT_SAVE_ERROR")
        self._seq += 1
        saved = {
            "enrollmentId": f"ENR-{self._seq:04d}",
            **record,
        }
        self.records.append(saved)
        return dict(saved)


class PortContainer:
    """Kontainer double untuk seluruh port eksternal U8 v1.0."""
    def __init__(self, initial_seats=None, fail_next_save=False):
        self.idempotency = FakeIdempotencyPort()
        self.seat = FakeSeatPort(initial_seats)
        self.enrollment = FakeEnrollmentPort(fail_next_save=fail_next_save)

    def total_mutating_calls(self):
        return (
            len(self.idempotency.calls["reserve"])
            + len(self.idempotency.calls["complete"])
            + len(self.idempotency.calls["abort"])
            + len(self.seat.calls["tryReserve"])
            + len(self.seat.calls["release"])
            + len(self.enrollment.calls["save"])
        )

    def total_all_calls(self):
        return len(self.idempotency.calls["find"]) + self.total_mutating_calls()
