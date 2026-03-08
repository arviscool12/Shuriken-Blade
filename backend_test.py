import requests
import sys
import json
import time
from datetime import datetime

class ShurikenAPITester:
    def __init__(self, base_url="https://shuriken-blade.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.session_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else self.api_url
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:200]}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, response = self.run_test(
            "Root API endpoint",
            "GET", 
            "",
            200
        )
        if success and isinstance(response, dict):
            expected_msg = "Shuriken Blade Beta API"
            actual_msg = response.get('message', '')
            if expected_msg in actual_msg:
                print(f"✅ Root message correct: {actual_msg}")
            else:
                print(f"⚠️  Root message unexpected: {actual_msg}")
        return success

    def test_create_session(self):
        """Test session creation"""
        success, response = self.run_test(
            "Create session",
            "POST",
            "sessions",
            200,
            data={"title": "Test Session"}
        )
        if success and response and 'id' in response:
            self.session_id = response['id']
            print(f"✅ Session created with ID: {self.session_id}")
            return True
        return False

    def test_list_sessions(self):
        """Test listing sessions"""
        success, response = self.run_test(
            "List sessions",
            "GET",
            "sessions", 
            200
        )
        if success and isinstance(response, list):
            print(f"✅ Found {len(response)} sessions")
            return True
        return False

    def test_greeting_chat(self):
        """Test greeting message"""
        if not self.session_id:
            print("❌ No session ID available for chat test")
            return False
            
        success, response = self.run_test(
            "Greeting chat",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "Hey"
            }
        )
        if success:
            if response.get('type') == 'greeting' and 'Shuriken Blade Beta' in response.get('answer', ''):
                print("✅ Greeting response correct")
                return True
            else:
                print(f"⚠️  Unexpected greeting response: {response}")
        return False

    def test_search_query(self):
        """Test search functionality"""
        if not self.session_id:
            print("❌ No session ID available for search test")
            return False
            
        success, response = self.run_test(
            "Search query",
            "POST", 
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "What is quantum computing"
            }
        )
        if success:
            if response.get('type') == 'search' and response.get('answer'):
                print("✅ Search response received")
                if response.get('sources'):
                    print(f"✅ Found {len(response['sources'])} sources")
                return True
            else:
                print(f"⚠️  Unexpected search response type: {response.get('type')}")
        return False

    def test_math_quadratic(self):
        """Test quadratic math equation"""
        if not self.session_id:
            print("❌ No session ID available for quadratic test")
            return False
            
        success, response = self.run_test(
            "Math quadratic (x^2 - 5x + 6 = 0)",
            "POST",
            "chat", 
            200,
            data={
                "session_id": self.session_id,
                "message": "solve x^2 - 5x + 6 = 0"
            }
        )
        if success:
            answer = response.get('answer', '')
            if response.get('type') == 'math' and ('x = 2' in answer or 'x = 3' in answer):
                print("✅ Quadratic equation solved correctly")
                if response.get('math_steps'):
                    steps = response['math_steps']
                    print(f"✅ Found {len(steps)} solution steps")
                    # Check for discriminant calculation
                    step_details = ' '.join([s.get('detail', '') for s in steps])
                    if 'discriminant' in step_details.lower() or 'D = ' in step_details:
                        print("✅ Discriminant calculation found in steps")
                        return True
                return True
            else:
                print(f"⚠️  Quadratic answer unexpected: {answer}")
        return False

    def test_math_derivative(self):
        """Test derivative calculation"""
        if not self.session_id:
            print("❌ No session ID available for derivative test")
            return False
            
        success, response = self.run_test(
            "Math derivative (x^3 + 2x)",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "derivative of x^3 + 2x"
            }
        )
        if success:
            answer = response.get('answer', '')
            if response.get('type') == 'derivative' and ('3*x**2 + 2' in answer or '3x^2 + 2' in answer):
                print("✅ Derivative calculated correctly")
                return True
            else:
                print(f"⚠️  Derivative answer unexpected: {answer}")
        return False

    def test_y_intercept_query(self):
        """Test y-intercept calculation"""
        if not self.session_id:
            print("❌ No session ID available for y-intercept test")
            return False
            
        success, response = self.run_test(
            "Y-intercept query (y = 3x + 7)",
            "POST",
            "chat",
            200, 
            data={
                "session_id": self.session_id,
                "message": "find y intercept of y = 3x + 7"
            }
        )
        if success:
            if response.get('type') == 'y-intercept' and '(0, 7)' in response.get('answer', ''):
                print("✅ Y-intercept calculated correctly")
                return True
            else:
                print(f"⚠️  Y-intercept answer unexpected: {response.get('answer')}")
        return False

    def test_identity_query(self):
        """Test identity/who are you query"""
        if not self.session_id:
            print("❌ No session ID available for identity test")
            return False
            
        success, response = self.run_test(
            "Identity query (who are you)",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "who are you"
            }
        )
        if success:
            answer = response.get('answer', '')
            if response.get('type') == 'identity' and 'Shuriken' in answer:
                print("✅ Identity response correct")
                return True
            else:
                print(f"⚠️  Identity answer unexpected: {answer[:100]}...")
        return False

    def test_error_cases(self):
        """Test error handling"""
        print("\n🔍 Testing error cases...")
        
        # Test empty message
        success1, _ = self.run_test(
            "Empty message error",
            "POST",
            "chat",
            400,
            data={"session_id": "test", "message": ""}
        )
        
        # Test non-existent session
        success2, _ = self.run_test(
            "Non-existent session error", 
            "GET",
            "sessions/nonexistent",
            404
        )
        
        return success1 and success2

    def test_get_session_details(self):
        """Test getting session with messages"""
        if not self.session_id:
            print("❌ No session ID available for session details test")
            return False
            
        success, response = self.run_test(
            "Get session details",
            "GET",
            f"sessions/{self.session_id}",
            200
        )
        if success:
            if 'session' in response and 'messages' in response:
                msg_count = len(response['messages'])
                print(f"✅ Session details retrieved with {msg_count} messages")
                return True
        return False

    def test_delete_session(self):
        """Test session deletion"""
        if not self.session_id:
            print("❌ No session ID available for deletion test")
            return False
            
        success, response = self.run_test(
            "Delete session",
            "DELETE",
            f"sessions/{self.session_id}",
            200
        )
        if success:
            print("✅ Session deleted successfully")
            return True
        return False

def main():
    # Setup  
    print("🚀 Starting Shuriken API Tests...\n")
    tester = ShurikenAPITester()
    
    # Run all tests
    tests = [
        tester.test_root_endpoint,
        tester.test_create_session,
        tester.test_list_sessions,
        tester.test_greeting_chat,
        tester.test_search_query,
        tester.test_math_quadratic,
        tester.test_y_intercept_query,
        tester.test_math_derivative,
        tester.test_identity_query,
        tester.test_get_session_details,
        tester.test_error_cases,
        tester.test_delete_session,
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            tester.tests_run += 1
        
        # Small delay between tests
        time.sleep(0.5)
    
    # Print results
    print(f"\n📊 Backend API Tests completed:")
    print(f"   Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"   Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())