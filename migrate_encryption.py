"""
Migration script to encrypt existing files in the Secure Cloud File Sharing
Run this once to encrypt all existing unencrypted files
"""

import os
from app import encrypt_file, get_encryption_key

def migrate_existing_files():
    """Encrypt all existing unencrypted files"""
    profiles_dir = "profiles"
    
    if not os.path.exists(profiles_dir):
        print("No profiles directory found")
        return
    
    for username in os.listdir(profiles_dir):
        user_path = os.path.join(profiles_dir, username)
        files_path = os.path.join(user_path, "files")
        
        if not os.path.isdir(files_path):
            continue
        
        print(f"\nProcessing user: {username}")
        
        for filename in os.listdir(files_path):
            file_path = os.path.join(files_path, filename)
            
            # Skip if already encrypted
            if filename.endswith('.enc'):
                print(f"  ✓ {filename} - Already encrypted")
                continue
            
            # Skip directories
            if os.path.isdir(file_path):
                continue
            
            try:
                # Read original file
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                
                # Encrypt file
                encrypted_data = encrypt_file(file_data, username)
                
                if encrypted_data:
                    # Save encrypted file
                    encrypted_path = file_path + '.enc'
                    with open(encrypted_path, 'wb') as f:
                        f.write(encrypted_data)
                    
                    # Remove original file
                    os.remove(file_path)
                    
                    print(f"  ✓ {filename} - Encrypted successfully")
                else:
                    print(f"  ✗ {filename} - Encryption failed")
                    
            except Exception as e:
                print(f"  ✗ {filename} - Error: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("Secure Cloud File Sharing - File Encryption Migration")
    print("=" * 60)
    print("\nThis script will encrypt all existing files using AES-256.")
    print("Original files will be replaced with encrypted versions.")
    print("\nWARNING: This is a one-way operation. Make backups first!")
    
    response = input("\nDo you want to proceed? (yes/no): ").lower().strip()
    
    if response == 'yes':
        migrate_existing_files()
        print("\n" + "=" * 60)
        print("Migration completed!")
        print("=" * 60)
    else:
        print("\nMigration cancelled.")
