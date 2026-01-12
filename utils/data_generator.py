"""
Data generator for auto-generating test registration data.
"""
import random
import string


class DataGenerator:
    """Generates random test data for registration simulation."""
    
    FIRST_NAMES = [
        "John", "Jane", "Michael", "Sarah", "David", "Emily", "James", "Jessica",
        "Robert", "Ashley", "William", "Amanda", "Richard", "Melissa", "Joseph", "Deborah",
        "Thomas", "Michelle", "Charles", "Carol", "Daniel", "Lisa", "Matthew", "Nancy"
    ]
    
    LAST_NAMES = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas", "Taylor",
        "Moore", "Jackson", "Martin", "Lee", "Thompson", "White", "Harris", "Clark"
    ]
    
    COUNTRIES = [
        "United States", "United Kingdom", "Canada", "Australia", "Germany", "France",
        "Italy", "Spain", "Netherlands", "Sweden", "Norway", "Denmark", "Finland",
        "Japan", "South Korea", "China", "India", "Brazil", "Mexico", "Argentina"
    ]
    
    GENDERS = ["Male", "Female", "Other", "Prefer not to say"]
    
    EMAIL_DOMAINS = [
        "example.com", "testmail.com", "demo.org", "sample.net", "mockmail.io"
    ]
    
    @staticmethod
    def generate_first_name():
        """Generate a random first name."""
        return random.choice(DataGenerator.FIRST_NAMES)
    
    @staticmethod
    def generate_last_name():
        """Generate a random last name."""
        return random.choice(DataGenerator.LAST_NAMES)
    
    @staticmethod
    def generate_username(first_name=None, last_name=None):
        """Generate a random username."""
        if first_name and last_name:
            base = f"{first_name.lower()}.{last_name.lower()}"
        else:
            base = random.choice(DataGenerator.FIRST_NAMES).lower()
        
        # Add random numbers
        numbers = ''.join(random.choices(string.digits, k=random.randint(3, 5)))
        return f"{base}{numbers}"
    
    @staticmethod
    def generate_password(length=12):
        """Generate a random password."""
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        return ''.join(random.choices(chars, k=length))
    
    @staticmethod
    def generate_email(username=None):
        """Generate a random recovery email."""
        if not username:
            username = DataGenerator.generate_username()
        domain = random.choice(DataGenerator.EMAIL_DOMAINS)
        return f"{username}@{domain}"
    
    @staticmethod
    def generate_country():
        """Generate a random country."""
        return random.choice(DataGenerator.COUNTRIES)
    
    @staticmethod
    def generate_gender():
        """Generate a random gender."""
        return random.choice(DataGenerator.GENDERS)
    
    @staticmethod
    def generate_all():
        """Generate all registration data at once."""
        first_name = DataGenerator.generate_first_name()
        last_name = DataGenerator.generate_last_name()
        username = DataGenerator.generate_username(first_name, last_name)
        password = DataGenerator.generate_password()
        recovery_email = DataGenerator.generate_email()
        country = DataGenerator.generate_country()
        gender = DataGenerator.generate_gender()
        
        return {
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "password": password,
            "recovery_email": recovery_email,
            "country": country,
            "gender": gender
        }
