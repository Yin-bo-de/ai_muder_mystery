import pytest
import asyncio
from backend.core.storage.memory import MemoryStorage

@pytest.mark.asyncio
async def test_memory_storage_basic():
    storage = MemoryStorage()

    # Test set and get
    await storage.set("test_key", "test_value")
    assert await storage.get("test_key") == "test_value"

    # Test exists
    assert await storage.exists("test_key") == True
    assert await storage.exists("non_exist") == False

    # Test delete
    await storage.delete("test_key")
    assert await storage.get("test_key") == None

    # Test expire
    await storage.set("expire_key", "expire_value", expire=1)
    assert await storage.get("expire_key") == "expire_value"
    await asyncio.sleep(1.1)
    assert await storage.get("expire_key") == None

@pytest.mark.asyncio
async def test_memory_storage_dict():
    storage = MemoryStorage()

    # Test dict storage
    test_dict = {"name": "test", "value": 123}
    await storage.set("dict_key", test_dict)
    result = await storage.get("dict_key")
    assert result == test_dict
    assert result["name"] == "test"
    assert result["value"] == 123
