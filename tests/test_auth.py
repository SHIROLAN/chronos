"""Tests for Authentication and RBAC."""
import pytest
from unittest.mock import patch

from app.auth.jwt_service import JWTService
from app.auth.password import hash_password, verify_password
from app.auth.rbac import Role, ROLE_PERMISSIONS, role_has_permission


class TestPassword:
    def test_hash_password(self):
        hashed = hash_password("test123")
        assert "$" in hashed
        parts = hashed.split("$")
        assert len(parts) == 2

    def test_verify_correct_password(self):
        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("mypassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_verify_invalid_hash(self):
        assert verify_password("test", "invalid") is False

    def test_different_hashes_for_same_password(self):
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2

    def test_verify_each_hash(self):
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert verify_password("same", h1) is True
        assert verify_password("same", h2) is True


class TestRBAC:
    def test_admin_has_all_permissions(self):
        for perm in ROLE_PERMISSIONS[Role.ADMIN]:
            assert role_has_permission(Role.ADMIN, perm)

    def test_auditor_permissions(self):
        assert role_has_permission(Role.AUDITOR, "products:read")
        assert role_has_permission(Role.AUDITOR, "events:read")
        assert not role_has_permission(Role.AUDITOR, "products:write")
        assert not role_has_permission(Role.AUDITOR, "products:delete")

    def test_viewer_permissions(self):
        assert role_has_permission(Role.VIEWER, "products:read")
        assert role_has_permission(Role.VIEWER, "events:read")
        assert not role_has_permission(Role.VIEWER, "products:write")
        assert not role_has_permission(Role.VIEWER, "rollback:execute")

    def test_role_hierarchy(self):
        from app.auth.rbac import ROLE_HIERARCHY
        assert ROLE_HIERARCHY[Role.ADMIN] > ROLE_HIERARCHY[Role.AUDITOR]
        assert ROLE_HIERARCHY[Role.AUDITOR] > ROLE_HIERARCHY[Role.VIEWER]


class TestJWTService:
    def setup_method(self):
        self.jwt = JWTService()

    def test_create_access_token(self):
        token = self.jwt.create_access_token(
            subject="user1", role=Role.ADMIN
        )
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_access_token(self):
        token = self.jwt.create_access_token(
            subject="user1", role=Role.VIEWER
        )
        payload = self.jwt.decode_token(token)
        assert payload["sub"] == "user1"
        assert payload["role"] == "viewer"
        assert payload["type"] == "access"

    def test_create_refresh_token(self):
        token = self.jwt.create_refresh_token(subject="user1")
        payload = self.jwt.decode_token(token)
        assert payload["sub"] == "user1"
        assert payload["type"] == "refresh"

    def test_get_user_id(self):
        token = self.jwt.create_access_token(
            subject="user-42", role=Role.AUDITOR
        )
        user_id = self.jwt.get_user_id_from_token(token)
        assert user_id == "user-42"

    def test_get_role(self):
        token = self.jwt.create_access_token(
            subject="user1", role=Role.ADMIN
        )
        role = self.jwt.get_role_from_token(token)
        assert role == Role.ADMIN

    def test_invalid_token(self):
        with pytest.raises(Exception):
            self.jwt.decode_token("invalid.token.here")
