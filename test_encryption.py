"""
Test script to verify AES encryption/decryption functionality
"""

from app import encrypt_file, decrypt_file
import os

def test_encryption():
    print("=" * 60)
    print("Testing AES-256 Encryption/Decryption")
    print("=" * 60)
    
    # Test data
    test_username = "testuser"
    test_data = b"This is a secret message that should be encrypted!"
    
    print(f"\n1. Original Data ({len(test_data)} bytes):")
    print(f"   {test_data.decode()}")
    
    # Encrypt
    print("\n2. Encrypting...")
    encrypted = encrypt_file(test_data, test_username)
    
    if encrypted:
        print(f"   ✓ Encryption successful!")
        print(f"   ✓ Encrypted size: {len(encrypted)} bytes")
        print(f"   ✓ Size increase: {len(encrypted) - len(test_data)} bytes (IV + Tag)")
        print(f"   ✓ First 32 bytes (hex): {encrypted[:32].hex()}")
    else:
        print("   ✗ Encryption failed!")
        return False
    
    # Decrypt
    print("\n3. Decrypting...")
    decrypted = decrypt_file(encrypted, test_username)
    
    if decrypted:
        print(f"   ✓ Decryption successful!")
        print(f"   ✓ Decrypted size: {len(decrypted)} bytes")
        print(f"   ✓ Decrypted data: {decrypted.decode()}")
    else:
        print("   ✗ Decryption failed!")
        return False
    
    # Verify
    print("\n4. Verification:")
    if test_data == decrypted:
        print("   ✓ SUCCESS: Original data matches decrypted data!")
        print("   ✓ Encryption/Decryption working correctly!")
    else:
        print("   ✗ FAILED: Data mismatch!")
        return False
    
    # Test with different user
    print("\n5. Testing access control (different user):")
    wrong_user_decrypt = decrypt_file(encrypted, "wronguser")
    
    if wrong_user_decrypt:
        print("   ✗ SECURITY ISSUE: Wrong user can decrypt!")
        return False
    else:
        print("   ✓ Access control working: Wrong user cannot decrypt!")
    
    # Test with image data (binary)
    print("\n6. Testing with binary data (simulating image):")
    binary_data = os.urandom(1024)  # Random binary data
    encrypted_binary = encrypt_file(binary_data, test_username)
    decrypted_binary = decrypt_file(encrypted_binary, test_username)
    
    if binary_data == decrypted_binary:
        print("   ✓ Binary data encryption/decryption works!")
    else:
        print("   ✗ Binary data test failed!")
        return False
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED! ✓")
    print("=" * 60)
    return True

if __name__ == "__main__":
    try:
        test_encryption()
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
