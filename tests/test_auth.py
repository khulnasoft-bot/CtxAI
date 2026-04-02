"""
Tests for authentication and authorization.
"""

import pytest
from helpers.auth import AuthManager, APIKeyManager


class TestAuthManager:
    def test_create_token(self):
        auth = AuthManager()
        token = auth.create_token("user123", ["user"])
        assert isinstance(token, str)
        assert len(token) > 0

    def test_verify_token(self):
        auth = AuthManager()
        token = auth.create_token("user123", ["user"])
        payload = auth.verify_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert "user" in payload["roles"]

    def test_expired_token(self):
        auth = AuthManager()
        auth.token_expiry = -1  # Expired
        token = auth.create_token("user123", ["user"])
        payload = auth.verify_token(token)
        assert payload is None

    def test_invalid_token(self):
        auth = AuthManager()
        payload = auth.verify_token("invalid.token.here")
        assert payload is None


class TestAPIKeyManager:
    def test_create_api_key(self):
        manager = APIKeyManager()
        key = manager.create_api_key("user123", "test-key", ["read"])
        assert isinstance(key, str)
        assert len(key) == 64  # 32 bytes hex

    def test_verify_api_key(self):
        manager = APIKeyManager()
        key = manager.create_api_key("user123", "test-key", ["read"])
        info = manager.verify_api_key(key)
        assert info is not None
        assert info["user_id"] == "user123"
        assert "read" in info["permissions"]

    def test_invalid_api_key(self):
        manager = APIKeyManager()
        info = manager.verify_api_key("invalid-key")
        assert info is None

    def test_revoke_api_key(self):
        manager = APIKeyManager()
        key = manager.create_api_key("user123", "test-key", ["read"])
        assert manager.verify_api_key(key) is not None
        assert manager.revoke_api_key(key)
        assert manager.verify_api_key(key) is None

    def test_list_user_keys(self):
        manager = APIKeyManager()
        key1 = manager.create_api_key("user123", "key1", ["read"])
        key2 = manager.create_api_key("user123", "key2", ["write"])
        key3 = manager.create_api_key("user456", "key3", ["read"])

        keys = manager.list_user_keys("user123")
        assert len(keys) == 2
        assert keys[0]["name"] == "key1"
        assert keys[1]["name"] == "key2"

        keys = manager.list_user_keys("user456")
        assert len(keys) == 1
        assert keys[0]["name"] == "key3"