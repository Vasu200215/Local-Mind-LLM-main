"""Simple API test script."""
import requests
import json

API_BASE = "http://localhost:8000"


def test_health():
    """Test health endpoint."""
    print("Testing /health...")
    response = requests.get(f"{API_BASE}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def test_chat():
    """Test chat endpoint."""
    print("Testing /chat...")
    payload = {
        "messages": [
            {"role": "user", "content": "Say hello in one sentence."}
        ],
        "model": "phi3:mini",
        "stream": False
    }
    response = requests.post(f"{API_BASE}/chat", json=payload)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Model: {data['model']}")
        print(f"Response: {data['message']['content']}")
        print(f"Usage: {data['usage']}")
    else:
        print(f"Error: {response.text}")
    print()


def test_embed():
    """Test embed endpoint."""
    print("Testing /embed...")
    payload = {
        "texts": ["hello", "world", "test"]
    }
    response = requests.post(f"{API_BASE}/embed", json=payload)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Model: {data['model']}")
        print(f"Embeddings: {len(data['embeddings'])} vectors")
        print(f"Dimension: {len(data['embeddings'][0])}")
    else:
        print(f"Error: {response.text}")
    print()


if __name__ == "__main__":
    print("=" * 50)
    print("LocalMind API Tests")
    print("=" * 50)
    print()
    
    try:
        test_health()
        test_chat()
        test_embed()
        print("✅ All tests completed!")
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to API.")
        print("   Make sure the backend is running: python -m app.main")
    except Exception as e:
        print(f"❌ Error: {e}")


