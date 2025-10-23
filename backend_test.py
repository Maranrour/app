#!/usr/bin/env python3

import requests
import sys
import json
import tempfile
import os
from datetime import datetime
from pathlib import Path

class PDFParserAPITester:
    def __init__(self, base_url="https://form-analyzer-3.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Response: {data}"
            self.log_test("Root endpoint", success, details)
            return success
        except Exception as e:
            self.log_test("Root endpoint", False, str(e))
            return False

    def test_get_documents_empty(self):
        """Test getting documents when database is empty"""
        try:
            response = requests.get(f"{self.api_url}/documents", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Documents count: {len(data)}"
            self.log_test("Get documents (empty)", success, details)
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get documents (empty)", False, str(e))
            return False, []

    def create_test_pdf(self):
        """Create a simple test PDF file"""
        try:
            # Create a simple PDF content (this is a minimal PDF structure)
            pdf_content = b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Test PDF Content) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000204 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
297
%%EOF"""
            
            # Create temporary PDF file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
                temp_file.write(pdf_content)
                return temp_file.name
        except Exception as e:
            print(f"Error creating test PDF: {e}")
            return None

    def test_parse_pdf_invalid_file(self):
        """Test parsing with invalid file type"""
        try:
            # Create a text file instead of PDF
            with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as temp_file:
                temp_file.write(b"This is not a PDF file")
                temp_file_path = temp_file.name

            with open(temp_file_path, 'rb') as f:
                files = {'file': ('test.txt', f, 'text/plain')}
                response = requests.post(f"{self.api_url}/parse-pdf", files=files, timeout=30)
            
            os.unlink(temp_file_path)
            
            success = response.status_code == 400
            details = f"Status: {response.status_code}"
            if response.status_code == 400:
                details += f", Error: {response.json().get('detail', 'No detail')}"
            
            self.log_test("Parse PDF - Invalid file type", success, details)
            return success
        except Exception as e:
            self.log_test("Parse PDF - Invalid file type", False, str(e))
            return False

    def test_parse_pdf_valid_file(self):
        """Test parsing with valid PDF file"""
        try:
            pdf_path = self.create_test_pdf()
            if not pdf_path:
                self.log_test("Parse PDF - Valid file", False, "Could not create test PDF")
                return False, None

            with open(pdf_path, 'rb') as f:
                files = {'file': ('test_document.pdf', f, 'application/pdf')}
                response = requests.post(f"{self.api_url}/parse-pdf", files=files, timeout=60)
            
            os.unlink(pdf_path)
            
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            doc_data = None
            
            if success:
                doc_data = response.json()
                details += f", Document ID: {doc_data.get('id', 'N/A')}"
                details += f", Filename: {doc_data.get('filename', 'N/A')}"
                details += f", Content length: {len(doc_data.get('parsed_content', ''))}"
            else:
                try:
                    error_data = response.json()
                    details += f", Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details += f", Response: {response.text[:200]}"
            
            self.log_test("Parse PDF - Valid file", success, details)
            return success, doc_data
        except Exception as e:
            self.log_test("Parse PDF - Valid file", False, str(e))
            return False, None

    def test_get_documents_with_data(self):
        """Test getting documents after uploading one"""
        try:
            response = requests.get(f"{self.api_url}/documents", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                data = response.json()
                details += f", Documents count: {len(data)}"
                if len(data) > 0:
                    details += f", First doc: {data[0].get('filename', 'N/A')}"
            
            self.log_test("Get documents (with data)", success, details)
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get documents (with data)", False, str(e))
            return False, []

    def test_get_specific_document(self, doc_id):
        """Test getting a specific document by ID"""
        try:
            response = requests.get(f"{self.api_url}/documents/{doc_id}", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                data = response.json()
                details += f", Document: {data.get('filename', 'N/A')}"
            else:
                try:
                    error_data = response.json()
                    details += f", Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details += f", Response: {response.text[:100]}"
            
            self.log_test("Get specific document", success, details)
            return success
        except Exception as e:
            self.log_test("Get specific document", False, str(e))
            return False

    def test_get_nonexistent_document(self):
        """Test getting a document that doesn't exist"""
        try:
            fake_id = "nonexistent-document-id"
            response = requests.get(f"{self.api_url}/documents/{fake_id}", timeout=10)
            success = response.status_code == 404
            details = f"Status: {response.status_code}"
            
            if response.status_code == 404:
                try:
                    error_data = response.json()
                    details += f", Error: {error_data.get('detail', 'Unknown error')}"
                except:
                    details += ", No JSON response"
            
            self.log_test("Get nonexistent document", success, details)
            return success
        except Exception as e:
            self.log_test("Get nonexistent document", False, str(e))
            return False

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting PDF Parser API Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 50)

        # Test 1: Root endpoint
        if not self.test_root_endpoint():
            print("❌ Root endpoint failed - API may be down")
            return self.get_summary()

        # Test 2: Get documents (empty)
        self.test_get_documents_empty()

        # Test 3: Invalid file upload
        self.test_parse_pdf_invalid_file()

        # Test 4: Valid PDF upload
        success, doc_data = self.test_parse_pdf_valid_file()
        
        # Test 5: Get documents (with data)
        self.test_get_documents_with_data()

        # Test 6: Get specific document (if we have one)
        if success and doc_data and doc_data.get('id'):
            self.test_get_specific_document(doc_data['id'])

        # Test 7: Get nonexistent document
        self.test_get_nonexistent_document()

        return self.get_summary()

    def get_summary(self):
        """Get test summary"""
        print("\n" + "=" * 50)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("❌ Some tests failed")
            failed_tests = [r for r in self.test_results if not r['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['details']}")
            return 1

def main():
    tester = PDFParserAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())