"""
Mock email and SMS services for registration simulation.
"""
import random
import time
import uuid


class MockEmailService:
    """Mock email service for verification simulation."""
    
    def __init__(self):
        self.verification_codes = {}
    
    def send_verification_email(self, email_address):
        """
        Simulate sending a verification email.
        Returns a verification code.
        """
        # Simulate network delay
        time.sleep(random.uniform(0.5, 1.5))
        
        # Generate verification code
        code = str(random.randint(100000, 999999))
        self.verification_codes[email_address] = code
        
        return code
    
    def verify_email_code(self, email_address, code):
        """Verify the email code."""
        stored_code = self.verification_codes.get(email_address)
        if stored_code and stored_code == code:
            return True
        return False
    
    def clear_session(self, email_address):
        """Clear session data for an email."""
        if email_address in self.verification_codes:
            del self.verification_codes[email_address]


class MockSMSService:
    """Mock SMS service for phone verification (optional)."""
    
    def __init__(self):
        self.verification_codes = {}
    
    def send_verification_sms(self, phone_number):
        """
        Simulate sending a verification SMS.
        Returns a verification code.
        """
        # Simulate network delay
        time.sleep(random.uniform(0.8, 2.0))
        
        # Generate verification code
        code = str(random.randint(100000, 999999))
        self.verification_codes[phone_number] = code
        
        return code
    
    def verify_sms_code(self, phone_number, code):
        """Verify the SMS code."""
        stored_code = self.verification_codes.get(phone_number)
        if stored_code and stored_code == code:
            return True
        return False
    
    def clear_session(self, phone_number):
        """Clear session data for a phone number."""
        if phone_number in self.verification_codes:
            del self.verification_codes[phone_number]


class MockSession:
    """Isolated session for each registration task."""
    
    def __init__(self, session_id=None):
        self.session_id = session_id or str(uuid.uuid4())
        self.email_service = MockEmailService()
        self.sms_service = MockSMSService()
        self.created_at = time.time()
        self.data = {}
    
    def clear(self):
        """Clear all session data."""
        self.email_service.verification_codes.clear()
        self.sms_service.verification_codes.clear()
        self.data.clear()
    
    def __del__(self):
        """Cleanup on session destruction."""
        self.clear()
