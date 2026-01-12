"""
Mock registration service that simulates account registration flow.
"""
import time
import random
from typing import Dict, Optional, Tuple
from core.mock_services import MockSession
from core.proxy_handler import ProxyHandler


class RegistrationService:
    """Simulates the registration process."""
    
    def __init__(self, session: MockSession, proxy_handler: Optional[ProxyHandler] = None):
        self.session = session
        self.proxy_handler = proxy_handler
        self.current_proxy = None
    
    def validate_input(self, data: Dict) -> Tuple[bool, str]:
        """
        Validate registration input data.
        Returns (is_valid, error_message)
        """
        required_fields = ["first_name", "last_name", "username", "password", "recovery_email"]
        
        field_names = {
            "first_name": "Tên",
            "last_name": "Họ",
            "username": "Tên đăng nhập",
            "password": "Mật khẩu",
            "recovery_email": "Email khôi phục"
        }
        
        for field in required_fields:
            if not data.get(field) or not data[field].strip():
                field_name = field_names.get(field, field.replace('_', ' ').title())
                return False, f"{field_name} là bắt buộc"
        
        # Validate username format
        username = data["username"]
        if len(username) < 3:
            return False, "Tên đăng nhập phải có ít nhất 3 ký tự"
        if not username.replace(".", "").replace("_", "").isalnum():
            return False, "Tên đăng nhập chứa ký tự không hợp lệ"
        
        # Validate password strength
        password = data["password"]
        if len(password) < 8:
            return False, "Mật khẩu phải có ít nhất 8 ký tự"
        
        # Validate email format (basic)
        email = data["recovery_email"]
        if "@" not in email or "." not in email.split("@")[1]:
            return False, "Định dạng email không hợp lệ"
        
        return True, ""
    
    def step_1_validate(self, data: Dict) -> Tuple[bool, str]:
        """Step 1: Input validation."""
        time.sleep(random.uniform(0.3, 0.8))
        return self.validate_input(data)
    
    def step_2_check_username_availability(self, username: str) -> Tuple[bool, str]:
        """Step 2: Check if username is available."""
        # Simulate network delay
        if self.current_proxy:
            proxy_result = self.proxy_handler.use_proxy(self.current_proxy)
            if not proxy_result["success"]:
                return False, f"Lỗi proxy: {proxy_result['error']}"
        
        time.sleep(random.uniform(0.5, 1.2))
        
        # Simulate 5% chance username is taken
        if random.random() < 0.05:
            return False, "Tên đăng nhập đã được sử dụng"
        
        return True, "Tên đăng nhập có sẵn"
    
    def step_3_send_verification_email(self, email: str) -> Tuple[bool, str]:
        """Step 3: Send verification email."""
        if self.current_proxy:
            proxy_result = self.proxy_handler.use_proxy(self.current_proxy)
            if not proxy_result["success"]:
                return False, f"Lỗi proxy: {proxy_result['error']}"
        
        try:
            code = self.session.email_service.send_verification_email(email)
            return True, f"Mã xác thực đã gửi: {code}"
        except Exception as e:
            return False, f"Gửi email thất bại: {str(e)}"
    
    def step_4_verify_email(self, email: str, code: str) -> Tuple[bool, str]:
        """Step 4: Verify email code."""
        time.sleep(random.uniform(0.2, 0.5))
        
        if self.session.email_service.verify_email_code(email, code):
            return True, "Email đã được xác thực thành công"
        else:
            return False, "Mã xác thực không hợp lệ"
    
    def step_5_finalize_registration(self, data: Dict) -> Tuple[bool, str]:
        """Step 5: Finalize registration."""
        if self.current_proxy:
            proxy_result = self.proxy_handler.use_proxy(self.current_proxy)
            if not proxy_result["success"]:
                return False, f"Lỗi proxy: {proxy_result['error']}"
        
        time.sleep(random.uniform(0.5, 1.0))
        
        # Simulate 2% chance of final failure
        if random.random() < 0.02:
            return False, "Đăng ký thất bại do lỗi máy chủ"
        
        return True, "Đăng ký hoàn tất thành công"
    
    def register(self, data: Dict, use_proxy: bool = False) -> Dict:
        """
        Execute the complete registration flow.
        Returns dict with 'success', 'message', 'steps'
        """
        steps = []
        self.current_proxy = None
        
        # Setup proxy if requested
        if use_proxy and self.proxy_handler:
            self.current_proxy = self.proxy_handler.get_random_proxy()
            if self.current_proxy:
                steps.append({
                    "step": "Proxy Setup",
                    "status": "success",
                    "message": f"Đang sử dụng proxy: {self.current_proxy}"
                })
            else:
                steps.append({
                    "step": "Proxy Setup",
                    "status": "warning",
                    "message": "Không có proxy, tiếp tục không dùng proxy"
                })
        
        # Step 1: Validate input
        is_valid, error_msg = self.step_1_validate(data)
        steps.append({
            "step": "Input Validation",
            "status": "success" if is_valid else "error",
            "message": error_msg if not is_valid else "Tất cả trường đã được xác thực"
        })
        
        if not is_valid:
            return {
                "success": False,
                "message": error_msg,
                "steps": steps,
                "session_id": self.session.session_id
            }
        
        # Step 2: Check username availability
        username_available, username_msg = self.step_2_check_username_availability(data["username"])
        steps.append({
            "step": "Username Check",
            "status": "success" if username_available else "error",
            "message": username_msg
        })
        
        if not username_available:
            return {
                "success": False,
                "message": username_msg,
                "steps": steps,
                "session_id": self.session.session_id
            }
        
        # Step 3: Send verification email
        email_sent, email_msg = self.step_3_send_verification_email(data["recovery_email"])
        steps.append({
            "step": "Send Verification Email",
            "status": "success" if email_sent else "error",
            "message": email_msg
        })
        
        if not email_sent:
            return {
                "success": False,
                "message": email_msg,
                "steps": steps,
                "session_id": self.session.session_id
            }
        
        # Extract code from message (for demo purposes)
        verification_code = email_msg.split(": ")[-1] if ":" in email_msg else None
        
        # Step 4: Verify email (auto-verify in simulation)
        if verification_code:
            email_verified, verify_msg = self.step_4_verify_email(data["recovery_email"], verification_code)
            steps.append({
                "step": "Email Verification",
                "status": "success" if email_verified else "error",
                "message": verify_msg
            })
            
            if not email_verified:
                return {
                    "success": False,
                    "message": verify_msg,
                    "steps": steps,
                    "session_id": self.session.session_id
                }
        
        # Step 5: Finalize registration
        final_success, final_msg = self.step_5_finalize_registration(data)
        steps.append({
            "step": "Finalize Registration",
            "status": "success" if final_success else "error",
            "message": final_msg
        })
        
        return {
            "success": final_success,
            "message": final_msg,
            "steps": steps,
            "session_id": self.session.session_id,
            "data": data
        }
