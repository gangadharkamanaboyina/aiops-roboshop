from collections import deque
from typing import Dict, List, Set

# Directed dependency map: service -> list of upstream services it calls/depends on.
SERVICE_DEPENDENCIES: Dict[str, List[str]] = {
    "frontend": ["catalogue", "user", "cart", "shipping", "payment"],
    "catalogue": ["mongodb"],
    "user": ["mongodb", "redis"],
    "cart": ["redis", "catalogue"],
    "shipping": ["cart", "mysql"],
    "payment": ["cart", "user", "rabbitmq"],
    "dispatch": ["rabbitmq"],
    "mongodb": [],
    "redis": [],
    "mysql": [],
    "rabbitmq": [],
}


def get_upstream_dependencies(service: str) -> List[str]:
    """Return direct and transitive dependencies that `service` relies on."""
    visited: Set[str] = set()
    queue = deque(SERVICE_DEPENDENCIES.get(service, []))
    while queue:
        dep = queue.popleft()
        if dep not in visited:
            visited.add(dep)
            queue.extend(SERVICE_DEPENDENCIES.get(dep, []))
    return sorted(visited)


def get_downstream_impact(service: str) -> List[str]:
    """Return services directly or transitively impacted if `service` degrades."""
    reverse: Dict[str, List[str]] = {name: [] for name in SERVICE_DEPENDENCIES}
    for name, deps in SERVICE_DEPENDENCIES.items():
        for dep in deps:
            reverse.setdefault(dep, []).append(name)

    visited: Set[str] = set()
    queue = deque(reverse.get(service, []))
    while queue:
        impacted = queue.popleft()
        if impacted not in visited:
            visited.add(impacted)
            queue.extend(reverse.get(impacted, []))
    return sorted(visited)
