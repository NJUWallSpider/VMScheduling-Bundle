import sys
from collections import OrderedDict, defaultdict, deque


def parse_tuple(line):
    text = line.strip()
    if not text.startswith("(") or not text.endswith(")"):
        raise ValueError(f"Invalid tuple line: {line!r}")
    return [part.strip() for part in text[1:-1].split(",")]


def choose_server(vm_type, server_types):
    vm_cpu, vm_mem, double_node = vm_type
    candidates = []
    for name, info in server_types.items():
        cpu, memory, hardware_cost, energy_cost = info
        if double_node:
            fits = cpu >= vm_cpu and memory >= vm_mem
        else:
            fits = cpu / 2 >= vm_cpu and memory / 2 >= vm_mem
        if fits:
            candidates.append((hardware_cost + energy_cost, hardware_cost, energy_cost, name))
    if not candidates:
        raise RuntimeError("No server type can host the VM.")
    return min(candidates)[3]


def main():
    lines = [line.rstrip("\n") for line in sys.stdin if line.strip()]
    cursor = 0

    server_count = int(lines[cursor])
    cursor += 1
    server_types = OrderedDict()
    for _ in range(server_count):
        name, cpu, memory, hardware_cost, energy_cost = parse_tuple(lines[cursor])
        cursor += 1
        server_types[name] = (int(cpu), int(memory), int(hardware_cost), int(energy_cost))

    vm_type_count = int(lines[cursor])
    cursor += 1
    vm_types = {}
    for _ in range(vm_type_count):
        name, cpu, memory, double_node = parse_tuple(lines[cursor])
        cursor += 1
        vm_types[name] = (int(cpu), int(memory), int(double_node) == 1)

    day_count = int(lines[cursor])
    cursor += 1
    next_server_id = 0
    live_vms = {}
    output = []

    for _ in range(day_count):
        request_count = int(lines[cursor])
        cursor += 1
        requests = []
        add_server_choices = []
        purchase_counts = OrderedDict()

        for _ in range(request_count):
            parts = parse_tuple(lines[cursor])
            cursor += 1
            if parts[0] == "add":
                _, vm_type_name, vm_id = parts
                server_type = choose_server(vm_types[vm_type_name], server_types)
                purchase_counts[server_type] = purchase_counts.get(server_type, 0) + 1
                add_server_choices.append((vm_id, vm_type_name, server_type))
                requests.append(("add", vm_type_name, vm_id))
            else:
                _, vm_id = parts
                requests.append(("del", vm_id))

        purchased_ids = defaultdict(deque)
        output.append(f"(purchase, {len(purchase_counts)})")
        for server_type, quantity in purchase_counts.items():
            output.append(f"({server_type}, {quantity})")
            for _ in range(quantity):
                purchased_ids[server_type].append(next_server_id)
                next_server_id += 1

        output.append("(migration, 0)")

        add_index = 0
        for request in requests:
            if request[0] == "add":
                _, vm_type_name, vm_id = request
                _, _, server_type = add_server_choices[add_index]
                add_index += 1
                server_id = purchased_ids[server_type].popleft()
                live_vms[vm_id] = server_id
                if vm_types[vm_type_name][2]:
                    output.append(f"({server_id})")
                else:
                    output.append(f"({server_id}, A)")
            else:
                _, vm_id = request
                live_vms.pop(vm_id, None)

    sys.stdout.write("\n".join(output))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
