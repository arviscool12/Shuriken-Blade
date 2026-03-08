"""
Shuriken API Backend Tests
Tests for: /api/chat, /api/sessions endpoints
Features: search queries, math queries, greetings, identity, slang translation, session management
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Session tracking for cleanup
created_session_ids = []


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def test_session(api_client):
    """Create a test session for chat tests"""
    response = api_client.post(f"{BASE_URL}/api/sessions", json={"title": "TEST_Session"})
    assert response.status_code == 200, f"Failed to create session: {response.text}"
    session_data = response.json()
    created_session_ids.append(session_data["id"])
    return session_data


@pytest.fixture(scope="module", autouse=True)
def cleanup_sessions(api_client):
    """Cleanup test sessions after all tests"""
    yield
    for session_id in created_session_ids:
        try:
            api_client.delete(f"{BASE_URL}/api/sessions/{session_id}")
        except Exception:
            pass


class TestAPIRoot:
    """Test root API endpoint"""
    
    def test_api_root(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Shuriken" in data["message"] or "Blade" in data["message"]
        print(f"✓ API root working: {data['message']}")


class TestSessionsCRUD:
    """Test session management CRUD operations"""
    
    def test_create_session(self, api_client):
        """POST /api/sessions - Create new session"""
        response = api_client.post(f"{BASE_URL}/api/sessions", json={"title": "TEST_NewSession"})
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data
        assert "title" in data
        assert "created_at" in data
        assert "updated_at" in data
        assert data["title"] == "TEST_NewSession"
        
        created_session_ids.append(data["id"])
        print(f"✓ Session created: {data['id']}")
    
    def test_list_sessions(self, api_client):
        """GET /api/sessions - List all sessions"""
        response = api_client.get(f"{BASE_URL}/api/sessions")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        # Verify at least one session exists
        assert len(data) >= 1
        
        # Check session structure
        if data:
            session = data[0]
            assert "id" in session
            assert "title" in session
            assert "created_at" in session
            assert "updated_at" in session
        print(f"✓ Listed {len(data)} sessions")
    
    def test_get_session_with_messages(self, api_client, test_session):
        """GET /api/sessions/{id} - Get session with messages"""
        response = api_client.get(f"{BASE_URL}/api/sessions/{test_session['id']}")
        assert response.status_code == 200
        
        data = response.json()
        assert "session" in data
        assert "messages" in data
        assert data["session"]["id"] == test_session["id"]
        assert isinstance(data["messages"], list)
        print(f"✓ Got session {test_session['id']} with {len(data['messages'])} messages")
    
    def test_get_nonexistent_session(self, api_client):
        """GET /api/sessions/{id} - Returns 404 for nonexistent"""
        response = api_client.get(f"{BASE_URL}/api/sessions/nonexistent-id-12345")
        assert response.status_code == 404
        print("✓ 404 returned for nonexistent session")
    
    def test_delete_session(self, api_client):
        """DELETE /api/sessions/{id} - Delete session"""
        # Create a session to delete
        create_response = api_client.post(f"{BASE_URL}/api/sessions", json={"title": "TEST_ToDelete"})
        assert create_response.status_code == 200
        session_id = create_response.json()["id"]
        
        # Delete it
        delete_response = api_client.delete(f"{BASE_URL}/api/sessions/{session_id}")
        assert delete_response.status_code == 200
        data = delete_response.json()
        assert data.get("success") == True
        
        # Verify it's gone
        get_response = api_client.get(f"{BASE_URL}/api/sessions/{session_id}")
        assert get_response.status_code == 404
        print(f"✓ Session {session_id} deleted and verified")


class TestChatGreetings:
    """Test greeting detection"""
    
    @pytest.mark.parametrize("greeting", ["hello", "hey", "hi", "yo"])
    def test_greeting_responses(self, api_client, test_session, greeting):
        """POST /api/chat - Greeting detection"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": greeting
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "greeting"
        assert "answer" in data
        assert "Shuriken" in data["answer"]
        print(f"✓ Greeting '{greeting}' detected, type: {data['type']}")
    
    def test_hey_whats_up(self, api_client, test_session):
        """POST /api/chat - Complex greeting 'hey whats up'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "hey whats up"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "greeting"
        print(f"✓ 'hey whats up' classified as greeting")


class TestChatIdentity:
    """Test identity question detection"""
    
    def test_who_are_you(self, api_client, test_session):
        """POST /api/chat - Identity question 'who are you'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "who are you"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "identity"
        assert "Shuriken" in data["answer"]
        assert "search" in data["answer"].lower() or "math" in data["answer"].lower()
        print(f"✓ Identity question detected, type: {data['type']}")
    
    def test_what_can_you_do(self, api_client, test_session):
        """POST /api/chat - Identity question 'what can you do'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "what can you do"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "identity"
        print(f"✓ 'what can you do' classified as identity")


class TestChatMath:
    """Test math query processing"""
    
    def test_quadratic_equation(self, api_client, test_session):
        """POST /api/chat - Math query 'solve x^2 - 5x + 6 = 0'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "solve x^2 - 5x + 6 = 0"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "math"
        assert "answer" in data
        assert "math_steps" in data
        assert len(data["math_steps"]) > 0, "Math steps should be present"
        
        # Solutions should be x = 2 and x = 3
        answer = data["answer"].lower()
        assert "2" in answer or "3" in answer
        print(f"✓ Math solved: {data['answer']}")
        print(f"  Steps: {len(data['math_steps'])} steps provided")
    
    def test_derivative(self, api_client, test_session):
        """POST /api/chat - Derivative calculation"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "derivative of x^3 + 2x"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "math"
        assert "math_steps" in data
        # Derivative of x^3 + 2x = 3x^2 + 2
        print(f"✓ Derivative computed: {data['answer']}")
    
    def test_integral(self, api_client, test_session):
        """POST /api/chat - Integral calculation"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "integral of x^2"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "math"
        assert "answer" in data
        # Integral of x^2 = x^3/3 + C
        print(f"✓ Integral computed: {data['answer']}")
    
    def test_y_intercept(self, api_client, test_session):
        """POST /api/chat - Y-intercept calculation"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "y-intercept of y = 2x + 5"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "math"
        assert "answer" in data
        # Y-intercept should be (0, 5)
        assert "5" in data["answer"]
        print(f"✓ Y-intercept found: {data['answer']}")


class TestChatSearch:
    """Test search query processing (Wikipedia + DuckDuckGo)"""
    
    def test_search_query_basic(self, api_client, test_session):
        """POST /api/chat - Search query returns summary with sources"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "what is quantum computing"
        }, timeout=30)
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "search"
        assert "answer" in data
        assert len(data["answer"]) > 50, "Answer should be substantial"
        assert "sources" in data
        
        # Validate sources structure
        if data["sources"]:
            source = data["sources"][0]
            assert "title" in source
            assert "url" in source
            assert "snippet" in source
        
        print(f"✓ Search answer: {data['answer'][:100]}...")
        print(f"  Sources: {len(data['sources'])} provided")
    
    def test_search_no_word_concatenation(self, api_client, test_session):
        """POST /api/chat - Search results should have clean text (no artifacts like 'Muskwas')"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "who is Elon Musk"
        }, timeout=30)
        assert response.status_code == 200
        
        data = response.json()
        answer = data["answer"]
        
        # Check for common concatenation artifacts
        bad_patterns = ["Muskwas", "Muskis", "wasthe", "isthe", "ofthe"]
        for pattern in bad_patterns:
            assert pattern not in answer, f"Found word concatenation artifact: {pattern}"
        
        print(f"✓ Clean text (no concatenation artifacts): {answer[:100]}...")


class TestChatSlang:
    """Test slang translation functionality"""
    
    def test_slang_translation(self, api_client, test_session):
        """POST /api/chat - Slang translation 'ngl tell me abt black holes'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "ngl tell me abt black holes"
        }, timeout=30)
        assert response.status_code == 200
        
        data = response.json()
        # Should be classified as search (slang translated then searched)
        assert data["type"] == "search"
        assert "answer" in data
        # Should contain info about black holes
        assert len(data["answer"]) > 20
        print(f"✓ Slang query processed: {data['answer'][:100]}...")
    
    def test_slang_with_abbreviations(self, api_client, test_session):
        """POST /api/chat - Multiple slang terms 'tbh wut is AI'"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "tbh wut is AI"
        }, timeout=30)
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "search"
        print(f"✓ Multi-slang query processed")


class TestChatEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_message(self, api_client, test_session):
        """POST /api/chat - Empty message should return 400"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": ""
        })
        assert response.status_code == 400
        print("✓ Empty message returns 400")
    
    def test_whitespace_message(self, api_client, test_session):
        """POST /api/chat - Whitespace-only message should return 400"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "   "
        })
        assert response.status_code == 400
        print("✓ Whitespace message returns 400")
    
    def test_missing_session_id(self, api_client):
        """POST /api/chat - Missing session_id should handle gracefully"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "message": "hello"
        })
        # Should return 422 (validation error) for missing required field
        assert response.status_code == 422
        print("✓ Missing session_id returns 422")


class TestResponseStructure:
    """Test response structure consistency"""
    
    def test_chat_response_has_required_fields(self, api_client, test_session):
        """Verify ChatResponse model fields"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "session_id": test_session["id"],
            "message": "hello"
        })
        assert response.status_code == 200
        
        data = response.json()
        required_fields = ["type", "answer", "sources", "math_steps", "thinking"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        assert isinstance(data["sources"], list)
        assert isinstance(data["math_steps"], list)
        print("✓ All required response fields present")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
