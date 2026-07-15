from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    AUDITOR = "auditor"
    VIEWER = "viewer"


ROLE_HIERARCHY: dict[Role, int] = {
    Role.ADMIN: 30,
    Role.AUDITOR: 20,
    Role.VIEWER: 10,
}

ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.ADMIN: {
        "products:read",
        "products:write",
        "products:delete",
        "events:read",
        "replay:read",
        "rollback:execute",
        "rollback:preview",
        "snapshots:read",
        "snapshots:create",
        "system:read",
        "system:admin",
        "auth:manage",
    },
    Role.AUDITOR: {
        "products:read",
        "events:read",
        "replay:read",
        "rollback:preview",
        "snapshots:read",
        "system:read",
    },
    Role.VIEWER: {
        "products:read",
        "events:read",
        "replay:read",
        "system:read",
    },
}


def role_has_permission(role: Role, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, set())


def role_at_least(role: Role, minimum: Role) -> bool:
    return ROLE_HIERARCHY.get(role, 0) >= ROLE_HIERARCHY.get(minimum, 0)
