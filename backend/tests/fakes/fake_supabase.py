from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any


@dataclass
class FakeResponse:
    data: Any


class FakeTableQuery:
    def __init__(self, client: "FakeSupabase", table_name: str) -> None:
        self.client = client
        self.table_name = table_name
        self.operation = "select"
        self.insert_payload: dict[str, Any] | None = None
        self.update_payload: dict[str, Any] | None = None
        self.filters: list[tuple[str, Any]] = []
        self.ordering: list[tuple[str, bool]] = []
        self.row_limit: int | None = None

    def select(self, _columns: str = "*") -> "FakeTableQuery":
        self.operation = "select"
        return self

    def insert(self, payload: dict[str, Any]) -> "FakeTableQuery":
        self.operation = "insert"
        self.insert_payload = deepcopy(payload)
        return self

    def update(self, payload: dict[str, Any]) -> "FakeTableQuery":
        self.operation = "update"
        self.update_payload = deepcopy(payload)
        return self

    def delete(self) -> "FakeTableQuery":
        self.operation = "delete"
        return self

    def eq(self, column: str, value: Any) -> "FakeTableQuery":
        self.filters.append((column, value))
        return self

    def order(self, column: str, desc: bool = False) -> "FakeTableQuery":
        self.ordering.append((column, desc))
        return self

    def limit(self, value: int) -> "FakeTableQuery":
        self.row_limit = value
        return self

    def execute(self) -> FakeResponse:
        if self.table_name in self.client.fail_tables:
            raise RuntimeError(f"simulated failure for {self.table_name}")
        if self.table_name in self.client.table_response_overrides:
            return FakeResponse(deepcopy(self.client.table_response_overrides[self.table_name]))
        if self.operation == "insert":
            inserted = self.client.insert_row(self.table_name, self.insert_payload or {})
            return FakeResponse([inserted])
        if self.operation == "update":
            updated = self.client.update_rows(
                self.table_name, self.update_payload or {}, self.filters
            )
            return FakeResponse(updated)
        if self.operation == "delete":
            deleted = self.client.delete_rows(self.table_name, self.filters)
            return FakeResponse(deleted)

        rows = [deepcopy(row) for row in self.client.tables[self.table_name]]
        for column, value in self.filters:
            rows = [row for row in rows if row.get(column) == value]
        for column, descending in reversed(self.ordering):
            rows.sort(key=lambda row: row.get(column), reverse=descending)
        if self.row_limit is not None:
            rows = rows[: self.row_limit]
        return FakeResponse(rows)


class FakeRpcQuery:
    def __init__(self, client: "FakeSupabase", name: str, params: dict[str, Any]) -> None:
        self.client = client
        self.name = name
        self.params = params

    def execute(self) -> FakeResponse:
        if self.name in self.client.fail_rpc_names:
            raise RuntimeError(f"simulated RPC failure for {self.name}")
        if self.name in self.client.rpc_response_overrides:
            return FakeResponse(deepcopy(self.client.rpc_response_overrides[self.name]))
        if self.name == "record_order_assessment_and_update_status":
            return FakeResponse(self.client.record_assessment(self.params))
        if self.name == "create_dispatch_assignment_and_shipment":
            return FakeResponse(self.client.create_dispatch(self.params))
        if self.name == "update_shipment_milestone":
            return FakeResponse(self.client.update_shipment_milestone(self.params))
        if self.name == "complete_order_if_ready":
            return FakeResponse(self.client.complete_order(self.params))
        raise RuntimeError(f"unsupported fake RPC: {self.name}")


class FakeSupabase:
    id_columns = {
        "profiles": "customer_id",
        "branches": "branch_id",
        "orders": "order_id",
        "order_assessments": "assessment_id",
        "vehicles": "vehicle_id",
        "drivers": "driver_id",
        "dispatch_assignments": "assignment_id",
        "payment_methods": "method_id",
        "payments": "payment_id",
        "receipts": "receipt_id",
        "shipments": "shipment_id",
        "trackings": "tracking_id",
        "tracking_points": "point_id",
        "proof_of_deliveries": "pod_id",
    }

    def __init__(self) -> None:
        self.tables: dict[str, list[dict[str, Any]]] = {
            table_name: [] for table_name in self.id_columns
        }
        self.fail_tables: set[str] = set()
        self.fail_rpc_names: set[str] = set()
        self.table_response_overrides: dict[str, Any] = {}
        self.rpc_response_overrides: dict[str, Any] = {}
        self._clock_tick = 0

    @classmethod
    def seeded(cls) -> "FakeSupabase":
        client = cls()
        client.tables["branches"] = [
            client.branch(1, "Ho Chi Minh Central", "Ho Chi Minh City"),
            client.branch(2, "Thu Duc", "Thu Duc City"),
            client.branch(3, "Binh Duong", "Binh Duong"),
        ]
        client.tables["profiles"] = [
            client.profile(
                1,
                "Nguyen Minh Anh",
                "customer",
                "INDIVIDUAL",
                5_000_000,
                email="minhanh@example.vn",
            ),
            client.profile(
                2, "Tran Gia Bao", "customer", "INDIVIDUAL", 12_000_000, email="giabao@example.vn"
            ),
            client.profile(
                3,
                "Saigon Retail Company",
                "customer",
                "B2B",
                250_000_000,
                email="info@saigonretail.vn",
            ),
            client.profile(
                4,
                "Mekong Foods Distribution",
                "customer",
                "B2B",
                500_000_000,
                email="ops@mekongfoods.vn",
            ),
            client.profile(
                100, "System Admin", "admin", "INDIVIDUAL", 0, email="admin@smartfleet.vn"
            ),
        ]
        client.tables["vehicles"] = [
            client.vehicle(1, 1, 12, "AVAILABLE"),
            client.vehicle(2, 1, 18, "AVAILABLE"),
            client.vehicle(3, 1, 100, "IN_USE"),
            client.vehicle(4, 1, 100, "MAINTENANCE"),
            client.vehicle(5, 2, 50, "AVAILABLE"),
        ]
        client.tables["drivers"] = [
            client.driver(1, "Tran Van A", "B2", "AVAILABLE", 1),
            client.driver(2, "Le Thi B", "C", "AVAILABLE", 1),
            client.driver(3, "Pham Van C", "B2", "ASSIGNED", 1),
            client.driver(4, "Hoang Van D", "C", "OFF_DUTY", 1),
            client.driver(5, "Nguyen Van E", "B2", "AVAILABLE", 2),
        ]
        return client

    def timestamp(self, offset: int = 0) -> str:
        base = datetime(2026, 7, 20, tzinfo=UTC)
        return (base + timedelta(minutes=offset)).isoformat()

    def next_timestamp(self) -> str:
        self._clock_tick += 1
        return self.timestamp(self._clock_tick)

    def table(self, table_name: str) -> FakeTableQuery:
        if table_name not in self.tables:
            raise RuntimeError(f"unsupported fake table: {table_name}")
        return FakeTableQuery(self, table_name)

    def rpc(self, function_name: str, params: dict[str, Any]) -> FakeRpcQuery:
        return FakeRpcQuery(self, function_name, params)

    def next_id(self, table_name: str) -> int:
        column = self.id_columns[table_name]
        return max((int(row[column]) for row in self.tables[table_name]), default=0) + 1

    def insert_row(self, table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        row = deepcopy(payload)
        id_column = self.id_columns[table_name]
        row.setdefault(id_column, self.next_id(table_name))
        now = self.next_timestamp()
        if table_name in {"tracking_points", "proof_of_deliveries"}:
            row.setdefault("timestamp", now)
        elif table_name == "receipts":
            row.setdefault("issued_timestamp", now)
        else:
            row.setdefault("created_at", now)
        if table_name in {
            "profiles",
            "branches",
            "orders",
            "vehicles",
            "drivers",
            "payment_methods",
            "payments",
            "shipments",
            "trackings",
        }:
            row.setdefault("updated_at", now)
        if table_name == "orders":
            snapshot = row.get("search_criteria_snapshot") or {}
            row.setdefault("pickup_location_extracted", snapshot.get("pickup_location"))
        if table_name == "dispatch_assignments":
            row.setdefault("assignment_timestamp", now)
        self.tables[table_name].append(row)
        return deepcopy(row)

    def update_rows(
        self, table_name: str, payload: dict[str, Any], filters: list[tuple[str, Any]]
    ) -> list[dict[str, Any]]:
        updated = []
        for row in self.tables[table_name]:
            match = all(row.get(col) == val for col, val in filters)
            if match:
                row.update(deepcopy(payload))
                row["updated_at"] = self.next_timestamp()
                updated.append(deepcopy(row))
        return updated

    def delete_rows(
        self, table_name: str, filters: list[tuple[str, Any]]
    ) -> list[dict[str, Any]]:
        deleted = [
            deepcopy(row)
            for row in self.tables[table_name]
            if all(row.get(col) == val for col, val in filters)
        ]
        self.tables[table_name] = [
            row
            for row in self.tables[table_name]
            if not all(row.get(col) == val for col, val in filters)
        ]
        return deleted

    def profile(
        self,
        customer_id: int,
        name: str,
        role: str,
        account_class: str,
        credit_limit: float,
        email: str | None = None,
        password: str = "password",
    ) -> dict[str, Any]:
        import hashlib

        password_hash = hashlib.sha256(("abc-trans-smartfm" + password).encode()).hexdigest()
        return {
            "customer_id": customer_id,
            "name": name,
            "email": email or f"cust{customer_id}@example.vn",
            "password_hash": password_hash,
            "role": role,
            "account_class": account_class,
            "credit_limit": credit_limit,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }

    def branch(self, branch_id: int, name: str, area: str) -> dict[str, Any]:
        return {
            "branch_id": branch_id,
            "branch_name": name,
            "location_area": area,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }

    def vehicle(
        self, vehicle_id: int, branch_id: int, capacity: float, status: str
    ) -> dict[str, Any]:
        return {
            "vehicle_id": vehicle_id,
            "plate_number": f"TEST-{vehicle_id:03d}",
            "capacity_volume": capacity,
            "status": status,
            "branch_id": branch_id,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }

    def driver(
        self,
        driver_id: int,
        full_name: str,
        license_class: str,
        status: str,
        branch_id: int,
        email: str | None = None,
        phone: str | None = None,
        password: str = "password",
    ) -> dict[str, Any]:
        import hashlib

        password_hash = hashlib.sha256(("abc-trans-smartfm" + password).encode()).hexdigest()
        return {
            "driver_id": driver_id,
            "full_name": full_name,
            "email": email or f"driver{driver_id}@smartfleet.vn",
            "phone": phone,
            "password_hash": password_hash,
            "license_class": license_class,
            "status": status,
            "branch_id": branch_id,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }

    def add_shipment(
        self,
        *,
        shipment_id: int | None = None,
        order_id: int = 1,
        assignment_id: int = 1,
        milestone: str = "PICKED_UP",
    ) -> dict[str, Any]:
        row = {
            "shipment_id": shipment_id or self.next_id("shipments"),
            "order_id": order_id,
            "assignment_id": assignment_id,
            "current_milestone": milestone,
            "estimated_eta": None,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }
        self.tables["shipments"].append(row)
        return row

    def add_tracking(
        self,
        *,
        tracking_id: int | None = None,
        shipment_id: int = 1,
        stream_status: str = "LIVE",
    ) -> dict[str, Any]:
        row = {
            "tracking_id": tracking_id or self.next_id("trackings"),
            "shipment_id": shipment_id,
            "stream_status": stream_status,
            "created_at": self.timestamp(),
            "updated_at": self.timestamp(),
        }
        self.tables["trackings"].append(row)
        return row

    def add_tracking_point(
        self,
        *,
        point_id: int | None = None,
        tracking_id: int = 1,
        latitude: float = 10.8231,
        longitude: float = 106.6297,
        timestamp_offset: int = 0,
    ) -> dict[str, Any]:
        row = {
            "point_id": point_id or self.next_id("tracking_points"),
            "tracking_id": tracking_id,
            "latitude": latitude,
            "longitude": longitude,
            "timestamp": self.timestamp(timestamp_offset),
        }
        self.tables["tracking_points"].append(row)
        return row

    def add_pod(
        self,
        *,
        pod_id: int | None = None,
        shipment_id: int = 1,
        recipient_signature: str = "Nguyen Van A",
        photo_evidence_url: str = "https://example.com/photo.jpg",
    ) -> dict[str, Any]:
        row = {
            "pod_id": pod_id or self.next_id("proof_of_deliveries"),
            "shipment_id": shipment_id,
            "recipient_signature": recipient_signature,
            "photo_evidence_url": photo_evidence_url,
            "timestamp": self.timestamp(),
        }
        self.tables["proof_of_deliveries"].append(row)
        return row

    def add_order(
        self,
        *,
        order_id: int | None = None,
        customer_id: int = 1,
        branch_id: int = 1,
        status: str = "PENDING_APPROVAL",
        volume_m3: float = 8,
        service_type: str | None = "STANDARD",
        created_offset: int = 0,
    ) -> dict[str, Any]:
        row = {
            "order_id": order_id or self.next_id("orders"),
            "customer_id": customer_id,
            "origin_branch_id": branch_id,
            "status": status,
            "search_criteria_snapshot": {
                "pickup_location": "District 1",
                "dropoff_location": "Thu Duc",
                "weight_kg": 100,
                "volume_m3": volume_m3,
                "service_type": service_type,
            },
            "pickup_location_extracted": "District 1",
            "created_at": self.timestamp(created_offset),
            "updated_at": self.timestamp(created_offset),
        }
        self.tables["orders"].append(row)
        return row

    def record_assessment(self, params: dict[str, Any]) -> dict[str, Any]:
        order = self.find("orders", "order_id", params["p_order_id"])
        if order is None:
            return {"updated": False, "reason": "ORDER_NOT_FOUND"}

        assessment = self.find("order_assessments", "order_id", params["p_order_id"])
        created_at = self.next_timestamp()
        if assessment is None:
            assessment = {
                "assessment_id": self.next_id("order_assessments"),
                "order_id": params["p_order_id"],
            }
            self.tables["order_assessments"].append(assessment)
        assessment.update(
            {
                "outcome": params["p_outcome"],
                "reason": params["p_reason"],
                "estimated_price": params.get("p_estimated_price"),
                "created_at": created_at,
            }
        )
        order["status"] = params["p_resulting_status"]
        order["updated_at"] = created_at
        return {
            "updated": True,
            "order_id": order["order_id"],
            "order_status": order["status"],
            "assessment_id": assessment["assessment_id"],
            "assessment_outcome": assessment["outcome"],
            "assessment_reason": assessment["reason"],
            "assessment_estimated_price": assessment.get("estimated_price"),
            "assessment_created_at": assessment["created_at"],
        }

    def complete_order(self, params: dict[str, Any]) -> dict[str, Any]:
        order_id = params["p_order_id"]
        order = self.find("orders", "order_id", order_id)
        if order is None:
            return {"completed": False, "reason": "ORDER_NOT_FOUND"}
        shipment = self.find("shipments", "order_id", order_id)
        if shipment is None or shipment.get("current_milestone") != "DELIVERED":
            return {
                "completed": False,
                "reason": "SHIPMENT_NOT_DELIVERED",
                "shipment_milestone": None if shipment is None else shipment["current_milestone"],
            }
        payment = self.find("payments", "order_id", order_id)
        if payment is None or payment.get("status") != "PAID":
            return {
                "completed": False,
                "reason": "PAYMENT_NOT_PAID",
                "payment_status": None if payment is None else payment["status"],
            }
        order["status"] = "COMPLETED"
        order["updated_at"] = self.next_timestamp()
        return {
            "completed": True,
            "reason": "COMPLETED",
            "order_id": order_id,
            "order_status": "COMPLETED",
        }

    def create_dispatch(self, params: dict[str, Any]) -> dict[str, Any]:
        order_id = params["p_order_id"]
        vehicle_id = params["p_vehicle_id"]
        driver_id = params["p_driver_id"]
        order = self.find("orders", "order_id", order_id)
        if order is None:
            return {"created": False, "reason": "ORDER_NOT_FOUND"}
        if order["status"] != "CONFIRMED_FOR_DISPATCH":
            return {"created": False, "reason": "ORDER_NOT_READY_FOR_DISPATCH"}
        vehicle = self.find("vehicles", "vehicle_id", vehicle_id)
        if vehicle is None or vehicle["status"] != "AVAILABLE":
            return {"created": False, "reason": "VEHICLE_NOT_AVAILABLE"}
        driver = self.find("drivers", "driver_id", driver_id)
        if driver is None or driver["status"] != "AVAILABLE":
            return {"created": False, "reason": "DRIVER_NOT_AVAILABLE"}
        active_assignment_ids = {
            shipment["assignment_id"]
            for shipment in self.tables["shipments"]
            if shipment.get("current_milestone") in {"PICKED_UP", "IN_TRANSIT"}
        }
        if any(
            assignment.get("vehicle_id") == vehicle_id
            and assignment.get("assignment_id") in active_assignment_ids
            for assignment in self.tables["dispatch_assignments"]
        ):
            return {"created": False, "reason": "VEHICLE_ACTIVE_ASSIGNMENT"}
        if any(
            assignment.get("driver_id") == driver_id
            and assignment.get("assignment_id") in active_assignment_ids
            for assignment in self.tables["dispatch_assignments"]
        ):
            return {"created": False, "reason": "DRIVER_ACTIVE_ASSIGNMENT"}
        if vehicle["branch_id"] != order["origin_branch_id"]:
            return {"created": False, "reason": "VEHICLE_BRANCH_MISMATCH"}
        requested_volume = order["search_criteria_snapshot"].get("volume_m3", 0)
        if vehicle["capacity_volume"] < requested_volume:
            return {"created": False, "reason": "VEHICLE_CAPACITY_INSUFFICIENT"}
        if driver["branch_id"] != order["origin_branch_id"]:
            return {"created": False, "reason": "DRIVER_BRANCH_MISMATCH"}
        if self.find("dispatch_assignments", "order_id", order_id) is not None:
            return {"created": False, "reason": "DISPATCH_ALREADY_EXISTS"}

        assignment = self.insert_row(
            "dispatch_assignments",
            {
                "order_id": order_id,
                "vehicle_id": vehicle_id,
                "driver_id": driver_id,
            },
        )
        vehicle.update({"status": "IN_USE", "updated_at": self.next_timestamp()})
        driver.update({"status": "ASSIGNED", "updated_at": self.next_timestamp()})
        order.update({"status": "DISPATCHED", "updated_at": self.next_timestamp()})
        shipment = self.insert_row(
            "shipments",
            {
                "order_id": order_id,
                "assignment_id": assignment["assignment_id"],
                "current_milestone": "PICKED_UP",
                "estimated_eta": None,
            },
        )
        return {
            "created": True,
            "reason": "CREATED",
            "assignment": assignment,
            "shipment": shipment,
        }

    def update_shipment_milestone(self, params: dict[str, Any]) -> dict[str, Any]:
        shipment = self.find("shipments", "shipment_id", params["p_shipment_id"])
        if shipment is None:
            return {"updated": False, "reason": "SHIPMENT_NOT_FOUND"}
        current = shipment["current_milestone"]
        target = params["p_milestone"]
        allowed = {
            "PICKED_UP": {"IN_TRANSIT", "DELIVERY_FAILED"},
            "IN_TRANSIT": {"DELIVERED", "DELIVERY_FAILED"},
        }
        if target not in allowed.get(current, set()):
            return {"updated": False, "reason": "INVALID_MILESTONE_TRANSITION"}

        shipment.update(
            {
                "current_milestone": target,
                "updated_at": self.next_timestamp(),
            }
        )
        if target in {"DELIVERED", "DELIVERY_FAILED"}:
            assignment = self.find(
                "dispatch_assignments",
                "assignment_id",
                shipment["assignment_id"],
            )
            if assignment is not None:
                vehicle = self.find("vehicles", "vehicle_id", assignment["vehicle_id"])
                driver = self.find("drivers", "driver_id", assignment["driver_id"])
                if vehicle is not None:
                    vehicle.update({"status": "AVAILABLE", "updated_at": self.next_timestamp()})
                if driver is not None:
                    driver.update({"status": "AVAILABLE", "updated_at": self.next_timestamp()})
        return {
            "updated": True,
            "reason": "UPDATED",
            "shipment_id": shipment["shipment_id"],
            "current_milestone": target,
        }

    def find(self, table_name: str, column: str, value: Any) -> dict[str, Any] | None:
        return next((row for row in self.tables[table_name] if row.get(column) == value), None)
