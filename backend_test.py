import requests
import sys
from datetime import datetime

class CampusGPTAPITester:
    def __init__(self, base_url="https://gpt-campus.preview.emergentagent.com"):
        self.base_url = base_url
        self.tokens = {}  # Store tokens for each role
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, token=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_seed_data(self):
        """Seed the database with test users"""
        print("\n🌱 Seeding database...")
        success, response = self.run_test(
            "Seed Database",
            "POST", 
            "seed",
            200
        )
        return success

    def test_login(self, email, password, role):
        """Test login and store token"""
        success, response = self.run_test(
            f"Login as {role}",
            "POST",
            "auth/login",
            200,
            data={"email": email, "password": password, "role": role}
        )
        if success and 'access_token' in response:
            self.tokens[role] = response['access_token']
            print(f"   Token stored for {role}")
            return True, response
        return False, {}

    def test_get_me(self, role):
        """Test getting current user info"""
        if role not in self.tokens:
            print(f"❌ No token available for {role}")
            return False
        
        success, response = self.run_test(
            f"Get Me ({role})",
            "GET",
            "auth/me",
            200,
            token=self.tokens[role]
        )
        return success

    def test_student_endpoints(self):
        """Test student-specific endpoints"""
        if 'student' not in self.tokens:
            print("❌ No student token available")
            return False
        
        # Test student dashboard
        success1, _ = self.run_test(
            "Student Dashboard",
            "GET",
            "student/dashboard",
            200,
            token=self.tokens['student']
        )
        
        # Test student history
        success2, _ = self.run_test(
            "Student History",
            "GET",
            "student/history",
            200,
            token=self.tokens['student']
        )
        
        return success1 and success2

    def test_faculty_endpoints(self):
        """Test faculty-specific endpoints"""
        if 'faculty' not in self.tokens:
            print("❌ No faculty token available")
            return False
        
        success, _ = self.run_test(
            "Faculty Dashboard",
            "GET",
            "faculty/dashboard",
            200,
            token=self.tokens['faculty']
        )
        
        return success

    def test_admin_endpoints(self):
        """Test admin-specific endpoints"""
        if 'admin' not in self.tokens:
            print("❌ No admin token available")
            return False
        
        # Test admin dashboard
        success1, _ = self.run_test(
            "Admin Dashboard",
            "GET",
            "admin/dashboard",
            200,
            token=self.tokens['admin']
        )
        
        # Test admin users list
        success2, _ = self.run_test(
            "Admin Users List",
            "GET",
            "admin/users",
            200,
            token=self.tokens['admin']
        )
        
        return success1 and success2

    def test_unauthorized_access(self):
        """Test that endpoints reject unauthorized access"""
        print("\n🔒 Testing unauthorized access...")
        
        # Test without token
        success1, _ = self.run_test(
            "Unauthorized Dashboard Access",
            "GET",
            "student/dashboard",
            401  # Should be unauthorized
        )
        
        # Test wrong role access (student trying to access admin)
        if 'student' in self.tokens:
            success2, _ = self.run_test(
                "Wrong Role Access (Student->Admin)",
                "GET",
                "admin/dashboard",
                403,  # Should be forbidden
                token=self.tokens['student']
            )
        else:
            success2 = False
            
        return success1 and success2

def main():
    print("🚀 Starting CampusGPT API Tests")
    print("=" * 50)
    
    tester = CampusGPTAPITester()
    
    # Test credentials
    test_users = [
        {"email": "student@campus.com", "password": "student123", "role": "student"},
        {"email": "faculty@campus.com", "password": "faculty123", "role": "faculty"},
        {"email": "admin@campus.com", "password": "admin123", "role": "admin"}
    ]
    
    # Seed database first
    if not tester.test_seed_data():
        print("⚠️  Seeding failed, but continuing with tests...")
    
    # Test login for all roles
    login_success = True
    for user in test_users:
        success, _ = tester.test_login(user["email"], user["password"], user["role"])
        if not success:
            login_success = False
            print(f"❌ Login failed for {user['role']}")
    
    if not login_success:
        print("❌ Login tests failed, stopping API tests")
        return 1
    
    # Test /auth/me for all roles
    for user in test_users:
        tester.test_get_me(user["role"])
    
    # Test role-specific endpoints
    tester.test_student_endpoints()
    tester.test_faculty_endpoints() 
    tester.test_admin_endpoints()
    
    # Test unauthorized access
    tester.test_unauthorized_access()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 API Tests Summary: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All API tests passed!")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())