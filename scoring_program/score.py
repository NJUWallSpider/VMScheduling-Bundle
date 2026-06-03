import json
import math
import os
from dataclasses import dataclass, field
from datetime import datetime as dt
from pathlib import Path


INVALID_TOTAL_COST = 10**18
EPS = 1e-9


class ScoringError(ValueError):
    def __init__(self, message, code="validation_error", **context):
        super().__init__(message)
        self.code = code
        self.context = context


@dataclass
class ServerType:
    name: str
    cpu: int
    memory: int
    hardware_cost: int
    energy_cost: int


@dataclass
class VMType:
    name: str
    cpu: int
    memory: int
    double_node: bool


@dataclass
class ServerState:
    server_id: int
    server_type: ServerType
    cpu_a: float = field(init=False)
    mem_a: float = field(init=False)
    cpu_b: float = field(init=False)
    mem_b: float = field(init=False)
    vms: set = field(default_factory=set)

    def __post_init__(self):
        self.cpu_a = self.server_type.cpu / 2.0
        self.mem_a = self.server_type.memory / 2.0
        self.cpu_b = self.server_type.cpu / 2.0
        self.mem_b = self.server_type.memory / 2.0


@dataclass
class VMState:
    vm_id: int
    vm_type: VMType
    server_id: int
    node: str | None


def file_preview(path, max_lines=8):
    p = Path(path)
    if not p.exists():
        return []
    return p.read_text(encoding="utf-8", errors="replace").splitlines()[:max_lines]


def file_info(path, include_preview=False):
    p = Path(path)
    info = {
        "path": str(p),
        "exists": p.exists(),
        "size": p.stat().st_size if p.exists() else None,
    }
    if include_preview:
        info["preview"] = file_preview(p)
    return info


def build_error_response(exc):
    if isinstance(exc, ScoringError):
        return {
            "error_code": exc.code,
            "reason": str(exc),
            "context": exc.context,
        }
    return {
        "error_code": "internal_error",
        "reason": str(exc),
        "context": {},
    }


def parse_tuple_line(line, *, file_name, line_no):
    text = line.strip()
    if not (text.startswith("(") and text.endswith(")")):
        raise ScoringError(
            f"{file_name} line {line_no} must be enclosed in parentheses.",
            code="invalid_tuple_syntax",
            file=file_name,
            line_no=line_no,
            line=line.rstrip("\n"),
        )
    return [part.strip() for part in text[1:-1].split(",")]


def parse_int(value, *, code, file_name, line_no, field_name):
    try:
        return int(value)
    except ValueError as exc:
        raise ScoringError(
            f"{file_name} line {line_no} has a non-integer {field_name}.",
            code=code,
            file=file_name,
            line_no=line_no,
            field=field_name,
            value=value,
        ) from exc


def read_instance(path):
    p = Path(path)
    file_name = p.name
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    index = 0

    def next_line():
        nonlocal index
        if index >= len(lines):
            raise ScoringError(
                f"{file_name} ended unexpectedly.",
                code="unexpected_end_of_instance",
                file=file_name,
            )
        index += 1
        return lines[index - 1], index

    line, line_no = next_line()
    server_count = parse_int(line.strip(), code="invalid_server_count", file_name=file_name, line_no=line_no, field_name="server_count")
    server_types = {}
    for _ in range(server_count):
        line, line_no = next_line()
        parts = parse_tuple_line(line, file_name=file_name, line_no=line_no)
        if len(parts) != 5:
            raise ScoringError(
                f"{file_name} line {line_no} must contain 5 server fields.",
                code="invalid_server_type_row",
                file=file_name,
                line_no=line_no,
                field_count=len(parts),
            )
        name = parts[0]
        if name in server_types:
            raise ScoringError(f"Duplicate server type {name}.", code="duplicate_server_type", server_type=name)
        values = [
            parse_int(parts[i], code="invalid_server_type_value", file_name=file_name, line_no=line_no, field_name=f"server_field_{i}")
            for i in range(1, 5)
        ]
        if any(value <= 0 for value in values):
            raise ScoringError(f"Server type {name} has non-positive values.", code="non_positive_server_type_value", server_type=name)
        server_types[name] = ServerType(name, *values)

    line, line_no = next_line()
    vm_type_count = parse_int(line.strip(), code="invalid_vm_type_count", file_name=file_name, line_no=line_no, field_name="vm_type_count")
    vm_types = {}
    for _ in range(vm_type_count):
        line, line_no = next_line()
        parts = parse_tuple_line(line, file_name=file_name, line_no=line_no)
        if len(parts) != 4:
            raise ScoringError(
                f"{file_name} line {line_no} must contain 4 VM fields.",
                code="invalid_vm_type_row",
                file=file_name,
                line_no=line_no,
                field_count=len(parts),
            )
        name = parts[0]
        if name in vm_types:
            raise ScoringError(f"Duplicate VM type {name}.", code="duplicate_vm_type", vm_type=name)
        cpu = parse_int(parts[1], code="invalid_vm_type_value", file_name=file_name, line_no=line_no, field_name="vm_cpu")
        memory = parse_int(parts[2], code="invalid_vm_type_value", file_name=file_name, line_no=line_no, field_name="vm_memory")
        double_node_flag = parse_int(parts[3], code="invalid_vm_type_value", file_name=file_name, line_no=line_no, field_name="double_node")
        if cpu <= 0 or memory <= 0 or double_node_flag not in (0, 1):
            raise ScoringError(f"VM type {name} has invalid values.", code="invalid_vm_type_value", vm_type=name)
        vm_types[name] = VMType(name, cpu, memory, double_node_flag == 1)

    line, line_no = next_line()
    day_count = parse_int(line.strip(), code="invalid_day_count", file_name=file_name, line_no=line_no, field_name="day_count")
    days = []
    for day_index in range(day_count):
        line, line_no = next_line()
        request_count = parse_int(line.strip(), code="invalid_request_count", file_name=file_name, line_no=line_no, field_name="request_count")
        day_requests = []
        for request_index in range(request_count):
            line, line_no = next_line()
            parts = parse_tuple_line(line, file_name=file_name, line_no=line_no)
            if not parts:
                raise ScoringError("Empty request row.", code="empty_request_row", file=file_name, line_no=line_no)
            if parts[0] == "add":
                if len(parts) != 3:
                    raise ScoringError(
                        "Add request must contain operation, VM type, and VM id.",
                        code="invalid_add_request",
                        file=file_name,
                        line_no=line_no,
                        day=day_index + 1,
                        request=request_index + 1,
                    )
                if parts[1] not in vm_types:
                    raise ScoringError(
                        f"Unknown VM type {parts[1]} in add request.",
                        code="unknown_vm_type_in_request",
                        file=file_name,
                        line_no=line_no,
                        vm_type=parts[1],
                    )
                vm_id = parse_int(parts[2], code="invalid_vm_id", file_name=file_name, line_no=line_no, field_name="vm_id")
                day_requests.append(("add", parts[1], vm_id))
            elif parts[0] == "del":
                if len(parts) != 2:
                    raise ScoringError(
                        "Delete request must contain operation and VM id.",
                        code="invalid_delete_request",
                        file=file_name,
                        line_no=line_no,
                        day=day_index + 1,
                        request=request_index + 1,
                    )
                vm_id = parse_int(parts[1], code="invalid_vm_id", file_name=file_name, line_no=line_no, field_name="vm_id")
                day_requests.append(("del", vm_id))
            else:
                raise ScoringError(
                    f"Unknown request operation {parts[0]}.",
                    code="unknown_request_operation",
                    file=file_name,
                    line_no=line_no,
                    operation=parts[0],
                )
        days.append(day_requests)

    return {
        "server_types": server_types,
        "vm_types": vm_types,
        "days": days,
        "line_count": len(lines),
    }


def read_output(path):
    p = Path(path)
    if not p.exists():
        raise ScoringError(
            f"Missing output file {p.name}.",
            code="missing_output_file",
            expected_file=p.name,
        )
    return [
        (line_no, line)
        for line_no, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), start=1)
        if line.strip()
    ]


def output_tuple(lines, cursor, output_name):
    if cursor >= len(lines):
        raise ScoringError(
            f"{output_name} ended before all required output was provided.",
            code="unexpected_end_of_output",
            output_file=output_name,
        )
    line_no, line = lines[cursor]
    return parse_tuple_line(line, file_name=output_name, line_no=line_no), line_no, cursor + 1


def parse_header(lines, cursor, output_name, expected_name, day_index):
    parts, line_no, cursor = output_tuple(lines, cursor, output_name)
    if len(parts) != 2 or parts[0] != expected_name:
        raise ScoringError(
            f"Expected ({expected_name}, n) at {output_name} line {line_no}.",
            code=f"invalid_{expected_name}_header",
            output_file=output_name,
            line_no=line_no,
            day=day_index + 1,
            row=parts,
        )
    count = parse_int(parts[1], code=f"invalid_{expected_name}_count", file_name=output_name, line_no=line_no, field_name=f"{expected_name}_count")
    if count < 0:
        raise ScoringError(
            f"{expected_name} count cannot be negative.",
            code=f"negative_{expected_name}_count",
            output_file=output_name,
            line_no=line_no,
            day=day_index + 1,
            count=count,
        )
    return count, line_no, cursor


def place_vm(server, vm_state):
    vm = vm_state.vm_type
    node = vm_state.node
    if vm.double_node:
        need_cpu = vm.cpu / 2.0
        need_mem = vm.memory / 2.0
        server.cpu_a -= need_cpu
        server.mem_a -= need_mem
        server.cpu_b -= need_cpu
        server.mem_b -= need_mem
    elif node == "A":
        server.cpu_a -= vm.cpu
        server.mem_a -= vm.memory
    elif node == "B":
        server.cpu_b -= vm.cpu
        server.mem_b -= vm.memory
    else:
        raise AssertionError("single-node VM must have node A or B")
    server.vms.add(vm_state.vm_id)


def remove_vm(server, vm_state):
    vm = vm_state.vm_type
    node = vm_state.node
    if vm.double_node:
        need_cpu = vm.cpu / 2.0
        need_mem = vm.memory / 2.0
        server.cpu_a += need_cpu
        server.mem_a += need_mem
        server.cpu_b += need_cpu
        server.mem_b += need_mem
    elif node == "A":
        server.cpu_a += vm.cpu
        server.mem_a += vm.memory
    elif node == "B":
        server.cpu_b += vm.cpu
        server.mem_b += vm.memory
    else:
        raise AssertionError("single-node VM must have node A or B")
    server.vms.remove(vm_state.vm_id)


def check_capacity(server, *, output_name, line_no, day_index, operation):
    if server.cpu_a < -EPS or server.mem_a < -EPS or server.cpu_b < -EPS or server.mem_b < -EPS:
        raise ScoringError(
            f"Server {server.server_id} exceeds node capacity after {operation}.",
            code="server_resource_overflow",
            output_file=output_name,
            line_no=line_no,
            day=day_index + 1,
            operation=operation,
            server_id=server.server_id,
            server_type=server.server_type.name,
            remaining={
                "cpu_a": server.cpu_a,
                "mem_a": server.mem_a,
                "cpu_b": server.cpu_b,
                "mem_b": server.mem_b,
            },
        )


def validate_deployment_shape(vm_type, node, *, output_name, line_no, day_index, vm_id, operation):
    if vm_type.double_node:
        if node is not None:
            raise ScoringError(
                f"Double-node VM {vm_id} must be deployed without a node suffix.",
                code="double_node_vm_has_node",
                output_file=output_name,
                line_no=line_no,
                day=day_index + 1,
                vm_id=vm_id,
                operation=operation,
                node=node,
            )
    elif node not in ("A", "B"):
        raise ScoringError(
            f"Single-node VM {vm_id} must be deployed to node A or B.",
            code="single_node_vm_missing_node",
            output_file=output_name,
            line_no=line_no,
            day=day_index + 1,
            vm_id=vm_id,
            operation=operation,
            node=node,
        )


def validate_and_score_instance(instance_path, output_path):
    instance = read_instance(instance_path)
    output_name = Path(output_path).name
    lines = read_output(output_path)
    cursor = 0

    servers = {}
    live_vms = {}
    hardware_cost = 0
    energy_cost = 0
    purchase_line_count = 0
    migration_count_total = 0
    deployment_count = 0

    for day_index, day_requests in enumerate(instance["days"]):
        purchase_type_count, _, cursor = parse_header(lines, cursor, output_name, "purchase", day_index)
        for _ in range(purchase_type_count):
            parts, line_no, cursor = output_tuple(lines, cursor, output_name)
            if len(parts) != 2:
                raise ScoringError(
                    "Purchase row must contain server type and quantity.",
                    code="invalid_purchase_row",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    row=parts,
                )
            server_type_name = parts[0]
            quantity = parse_int(parts[1], code="invalid_purchase_quantity", file_name=output_name, line_no=line_no, field_name="purchase_quantity")
            if server_type_name not in instance["server_types"]:
                raise ScoringError(
                    f"Unknown purchased server type {server_type_name}.",
                    code="unknown_purchased_server_type",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    server_type=server_type_name,
                )
            if quantity <= 0:
                raise ScoringError(
                    "Purchase quantity must be positive.",
                    code="non_positive_purchase_quantity",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    quantity=quantity,
                )
            server_type = instance["server_types"][server_type_name]
            for _ in range(quantity):
                server_id = len(servers)
                servers[server_id] = ServerState(server_id, server_type)
                hardware_cost += server_type.hardware_cost
            purchase_line_count += 1

        migration_count, _, cursor = parse_header(lines, cursor, output_name, "migration", day_index)
        migration_limit = math.floor(len(live_vms) / 200)
        if migration_count > migration_limit:
            raise ScoringError(
                f"Day {day_index + 1} migrates {migration_count} VMs but the limit is {migration_limit}.",
                code="migration_limit_exceeded",
                output_file=output_name,
                day=day_index + 1,
                migration_count=migration_count,
                migration_limit=migration_limit,
                live_vm_count=len(live_vms),
            )

        for migration_index in range(migration_count):
            parts, line_no, cursor = output_tuple(lines, cursor, output_name)
            if len(parts) not in (2, 3):
                raise ScoringError(
                    "Migration row must contain VM id, target server id, and optional node.",
                    code="invalid_migration_row",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    migration=migration_index + 1,
                    row=parts,
                )
            vm_id = parse_int(parts[0], code="invalid_migration_vm_id", file_name=output_name, line_no=line_no, field_name="vm_id")
            target_server_id = parse_int(parts[1], code="invalid_migration_server_id", file_name=output_name, line_no=line_no, field_name="server_id")
            node = parts[2] if len(parts) == 3 else None
            if vm_id not in live_vms:
                raise ScoringError(
                    f"Cannot migrate nonexistent or deleted VM {vm_id}.",
                    code="migration_unknown_vm",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    vm_id=vm_id,
                )
            if target_server_id not in servers:
                raise ScoringError(
                    f"Cannot migrate VM {vm_id} to nonexistent server {target_server_id}.",
                    code="migration_unknown_server",
                    output_file=output_name,
                    line_no=line_no,
                    day=day_index + 1,
                    vm_id=vm_id,
                    server_id=target_server_id,
                )
            vm_state = live_vms[vm_id]
            validate_deployment_shape(vm_state.vm_type, node, output_name=output_name, line_no=line_no, day_index=day_index, vm_id=vm_id, operation="migration")
            old_server = servers[vm_state.server_id]
            new_server = servers[target_server_id]
            remove_vm(old_server, vm_state)
            vm_state.server_id = target_server_id
            vm_state.node = node
            place_vm(new_server, vm_state)
            check_capacity(new_server, output_name=output_name, line_no=line_no, day_index=day_index, operation="migration")
            migration_count_total += 1

        for request_index, request in enumerate(day_requests):
            if request[0] == "add":
                _, vm_type_name, vm_id = request
                parts, line_no, cursor = output_tuple(lines, cursor, output_name)
                if len(parts) not in (1, 2):
                    raise ScoringError(
                        "Deployment row must contain server id and optional node.",
                        code="invalid_deployment_row",
                        output_file=output_name,
                        line_no=line_no,
                        day=day_index + 1,
                        request=request_index + 1,
                        row=parts,
                    )
                server_id = parse_int(parts[0], code="invalid_deployment_server_id", file_name=output_name, line_no=line_no, field_name="server_id")
                node = parts[1] if len(parts) == 2 else None
                if server_id not in servers:
                    raise ScoringError(
                        f"Cannot deploy VM {vm_id} to nonexistent server {server_id}.",
                        code="deployment_unknown_server",
                        output_file=output_name,
                        line_no=line_no,
                        day=day_index + 1,
                        request=request_index + 1,
                        vm_id=vm_id,
                        server_id=server_id,
                    )
                if vm_id in live_vms:
                    raise ScoringError(
                        f"VM {vm_id} is added while already live.",
                        code="duplicate_live_vm",
                        output_file=output_name,
                        line_no=line_no,
                        day=day_index + 1,
                        request=request_index + 1,
                        vm_id=vm_id,
                    )
                vm_type = instance["vm_types"][vm_type_name]
                validate_deployment_shape(vm_type, node, output_name=output_name, line_no=line_no, day_index=day_index, vm_id=vm_id, operation="deployment")
                vm_state = VMState(vm_id, vm_type, server_id, node)
                place_vm(servers[server_id], vm_state)
                check_capacity(servers[server_id], output_name=output_name, line_no=line_no, day_index=day_index, operation="deployment")
                live_vms[vm_id] = vm_state
                deployment_count += 1
            else:
                _, vm_id = request
                if vm_id not in live_vms:
                    raise ScoringError(
                        f"Delete request references nonexistent or already deleted VM {vm_id}.",
                        code="delete_unknown_vm",
                        output_file=output_name,
                        day=day_index + 1,
                        request=request_index + 1,
                        vm_id=vm_id,
                    )
                vm_state = live_vms.pop(vm_id)
                remove_vm(servers[vm_state.server_id], vm_state)

        energy_cost += sum(server.server_type.energy_cost for server in servers.values() if server.vms)

    if cursor != len(lines):
        line_no, line = lines[cursor]
        raise ScoringError(
            f"{output_name} contains extra output after the final day.",
            code="extra_output",
            output_file=output_name,
            line_no=line_no,
            line=line,
        )

    total_cost = hardware_cost + energy_cost
    return {
        "instance": Path(instance_path).name,
        "output_file": output_name,
        "valid": True,
        "hardware_cost": hardware_cost,
        "energy_cost": energy_cost,
        "total_cost": total_cost,
        "server_count": len(servers),
        "live_vm_count_end": len(live_vms),
        "purchase_line_count": purchase_line_count,
        "migration_count": migration_count_total,
        "deployment_count": deployment_count,
        "day_count": len(instance["days"]),
    }


def find_reference_instances(reference_dir):
    return sorted(Path(reference_dir).rglob("*.txt"))


class Scoring:
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.reference_dir = None
        self.prediction_dir = None
        self.scores_dict = {}
        self.debug_records = {}

    def start_timer(self):
        self.start_time = dt.now()

    def stop_timer(self):
        self.end_time = dt.now()

    def get_duration(self):
        if self.start_time is None or self.end_time is None:
            return None
        return self.end_time - self.start_time

    def load_reference_data(self, reference_dir):
        print("[*] Reading VM scheduling reference data")
        self.reference_dir = Path(reference_dir)

    def load_ingestion_result(self, predictions_dir):
        print("[*] Reading contestant outputs")
        self.prediction_dir = Path(predictions_dir)

    def compute_scores(self):
        print("[*] Computing VM scheduling cost")
        instance_records = []
        try:
            instances = find_reference_instances(self.reference_dir)
            if not instances:
                raise ScoringError(
                    "No .txt reference instances found.",
                    code="missing_reference_instances",
                    reference_dir=str(self.reference_dir),
                )

            totals = {
                "hardware_cost": 0,
                "energy_cost": 0,
                "total_cost": 0,
            }
            for instance_path in instances:
                output_path = self.prediction_dir / f"{instance_path.name}.out"
                metrics = validate_and_score_instance(instance_path, output_path)
                instance_records.append(metrics)
                totals["hardware_cost"] += metrics["hardware_cost"]
                totals["energy_cost"] += metrics["energy_cost"]
                totals["total_cost"] += metrics["total_cost"]

            self.scores_dict = {
                "total_cost": totals["total_cost"],
                "hardware_cost": totals["hardware_cost"],
                "energy_cost": totals["energy_cost"],
                "valid": 1,
                "message": "Submission is valid.",
            }
            self.debug_records = {
                "valid": True,
                "reason": None,
                "reference_dir": str(self.reference_dir),
                "prediction_dir": str(self.prediction_dir),
                "instances": instance_records,
                "totals": totals,
            }
        except Exception as exc:
            error_response = build_error_response(exc)
            self.scores_dict = {
                "total_cost": INVALID_TOTAL_COST,
                "hardware_cost": INVALID_TOTAL_COST,
                "energy_cost": INVALID_TOTAL_COST,
                "valid": 0,
                "message": "Submission is invalid. See reason and context for the first detected issue.",
                **error_response,
            }
            self.debug_records = {
                "valid": False,
                **error_response,
                "reference_dir": str(self.reference_dir),
                "prediction_dir": str(self.prediction_dir),
                "instances": instance_records,
                "exception": repr(exc),
            }
        print("[*] Cost summary:")
        print("    Total Cost\tHardware Cost\tEnergy Cost")
        print(
            f"    {self.scores_dict['total_cost']}\t"
            f"{self.scores_dict['hardware_cost']}\t"
            f"{self.scores_dict['energy_cost']}"
        )
        if not self.scores_dict.get("valid"):
            print(f"[-] Invalid submission: {self.scores_dict.get('reason')}")

    def write_scores(self, output_dir):
        print("[*] Writing scores")
        os.makedirs(output_dir, exist_ok=True)
        score_file = Path(output_dir) / "scores.json"
        with score_file.open("w", encoding="utf-8") as f_score:
            json.dump(self.scores_dict, f_score, ensure_ascii=False, indent=2)
        debug_file = Path(output_dir) / "scoring_debug.json"
        with debug_file.open("w", encoding="utf-8") as f_debug:
            json.dump(self.debug_records, f_debug, ensure_ascii=False, indent=2)
        print(f"[*] Wrote scoring debug to {debug_file}")
