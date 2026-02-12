"""
Secure Credential Storage
Encrypts and stores AWS IAM credentials per user
"""

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os
import json
import base64
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Master encryption key - Loaded from environment variables
CREDENTIAL_MASTER_KEY = os.getenv('ENCRYPTION_MASTER_PASSWORD', 'CloudDriveSecureMasterKey2025')

def get_credential_encryption_key():
    """Generate encryption key for credentials"""
    salt = b'CredentialSalt2025'
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return kdf.derive(CREDENTIAL_MASTER_KEY.encode())

def encrypt_credentials(access_key_id, secret_access_key, console_password=None):
    """
    Encrypt AWS credentials
    
    Args:
        access_key_id: AWS access key ID
        secret_access_key: AWS secret access key
        console_password: Optional console password for AWS Console access
    
    Returns:
        str: Base64-encoded encrypted credentials
    """
    try:
        key = get_credential_encryption_key()
        iv = os.urandom(16)
        
        # Create credential JSON
        cred_data = json.dumps({
            'access_key_id': access_key_id,
            'secret_access_key': secret_access_key,
            'console_password': console_password,
            'region': 'us-east-1'
        })
        
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        encrypted_data = encryptor.update(cred_data.encode()) + encryptor.finalize()
        
        # Combine IV + Tag + Encrypted Data and encode as base64
        combined = iv + encryptor.tag + encrypted_data
        return base64.b64encode(combined).decode('utf-8')
        
    except Exception as e:
        print(f"Encryption error: {e}")
        return None

def decrypt_credentials(encrypted_data):
    """
    Decrypt AWS credentials
    
    Args:
        encrypted_data: Base64-encoded encrypted credentials
    
    Returns:
        dict: {'access_key_id': str, 'secret_access_key': str} or None
    """
    try:
        key = get_credential_encryption_key()
        
        # Decode from base64
        combined = base64.b64decode(encrypted_data)
        
        # Extract IV, Tag, and encrypted content
        iv = combined[:16]
        tag = combined[16:32]
        encrypted_content = combined[32:]
        
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(iv, tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        decrypted_data = decryptor.update(encrypted_content) + decryptor.finalize()
        
        # Parse JSON
        cred_data = json.loads(decrypted_data.decode('utf-8'))
        return cred_data
        
    except Exception as e:
        print(f"Decryption error: {e}")
        return None

def save_user_credentials(username, access_key_id, secret_access_key, console_password=None):
    """
    Encrypt and save user's AWS credentials to file
    
    Args:
        username: Application username
        access_key_id: AWS access key ID
        secret_access_key: AWS secret access key
        console_password: Optional console password for AWS Console access
    
    Returns:
        bool: True if successful
    """
    try:
        encrypted_creds = encrypt_credentials(access_key_id, secret_access_key, console_password)
        if not encrypted_creds:
            return False
        
        cred_file = f"profiles/{username}/aws_credentials.enc"
        with open(cred_file, 'w') as f:
            f.write(encrypted_creds)
        
        return True
        
    except Exception as e:
        print(f"Error saving credentials: {e}")
        return False

def load_user_credentials(username):
    """
    Load and decrypt user's AWS credentials
    
    Args:
        username: Application username
    
    Returns:
        dict: {'access_key_id': str, 'secret_access_key': str, 'console_password': str, 'region': str} or None
    """
    try:
        cred_file = f"profiles/{username}/aws_credentials.enc"
        
        if not os.path.exists(cred_file):
            return None
        
        with open(cred_file, 'r') as f:
            encrypted_creds = f.read()
        
        return decrypt_credentials(encrypted_creds)
        
    except Exception as e:
        print(f"Error loading credentials: {e}")
        return None

def delete_user_credentials(username):
    """
    Delete user's stored AWS credentials
    
    Args:
        username: Application username
    
    Returns:
        bool: True if successful
    """
    try:
        cred_file = f"profiles/{username}/aws_credentials.enc"
        
        if os.path.exists(cred_file):
            os.remove(cred_file)
            return True
        
        return False
        
    except Exception as e:
        print(f"Error deleting credentials: {e}")
        return False

if __name__ == "__main__":
    # Test encryption/decryption
    print("Testing credential encryption...")
    
    test_access_key = "AKIAIOSFODNN7EXAMPLE"
    test_secret_key = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
    
    # Encrypt
    encrypted = encrypt_credentials(test_access_key, test_secret_key)
    print(f"Encrypted: {encrypted[:50]}...")
    
    # Decrypt
    decrypted = decrypt_credentials(encrypted)
    print(f"Decrypted: {decrypted}")
    
    # Verify
    assert decrypted['access_key_id'] == test_access_key
    assert decrypted['secret_access_key'] == test_secret_key
    print("✓ Encryption/Decryption working correctly")
