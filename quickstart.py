"""
Quick Start Script for IAM Per-User S3 Access
Tests the complete workflow
"""

import sys
import os

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def main():
    print_header("IAM Per-User S3 Access - Quick Start")
    
    # Check if configuration is done
    print("\n[Step 1] Checking configuration...")
    
    try:
        from iam_manager import (
            AWS_ADMIN_ACCESS_KEY,
            AWS_ADMIN_SECRET_KEY,
            S3_BUCKET_NAME,
            ensure_s3_bucket_exists
        )
        
        if AWS_ADMIN_ACCESS_KEY == 'YOUR_ADMIN_AWS_ACCESS_KEY_ID':
            print("❌ AWS credentials not configured!")
            print("\n👉 Action Required:")
            print("   1. Open iam_manager.py")
            print("   2. Update lines 9-12 with your AWS credentials")
            print("   3. Run this script again")
            return
        
        print("✓ AWS credentials configured")
        
    except ImportError as e:
        print(f"❌ Error importing modules: {e}")
        print("\n👉 Install dependencies: pip install -r requirements.txt")
        return
    
    # Check S3 bucket
    print("\n[Step 2] Checking S3 bucket...")
    if ensure_s3_bucket_exists():
        print(f"✓ S3 bucket ready: {S3_BUCKET_NAME}")
    else:
        print("❌ S3 bucket check failed")
        print(f"\n👉 Create bucket manually:")
        print(f"   aws s3 mb s3://{S3_BUCKET_NAME}")
        return
    
    # Test IAM user creation
    print("\n[Step 3] Testing IAM user creation...")
    test_username = "quickstart-test-user"
    
    try:
        from iam_manager import (
            create_iam_user_for_app_user,
            test_user_access,
            delete_iam_user_for_app_user
        )
        
        print(f"   Creating IAM user: {test_username}")
        creds = create_iam_user_for_app_user(test_username)
        
        if not creds:
            print("❌ Failed to create IAM user")
            return
        
        print(f"✓ IAM user created")
        print(f"   Access Key: {creds['access_key_id']}")
        print(f"   IAM Username: {creds['iam_username']}")
        
        # Test access
        print("\n[Step 4] Testing S3 access permissions...")
        if test_user_access(test_username, creds['access_key_id'], creds['secret_access_key']):
            print("✓ All access tests passed!")
        else:
            print("❌ Access test failed")
        
        # Clean up
        print("\n[Step 5] Cleaning up test user...")
        if delete_iam_user_for_app_user(test_username):
            print("✓ Test IAM user deleted")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    
    # Test credential encryption
    print("\n[Step 6] Testing credential encryption...")
    try:
        from credential_manager import encrypt_credentials, decrypt_credentials
        
        test_key = "AKIAIOSFODNN7EXAMPLE"
        test_secret = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        
        encrypted = encrypt_credentials(test_key, test_secret)
        if encrypted:
            decrypted = decrypt_credentials(encrypted)
            if decrypted and decrypted['access_key_id'] == test_key:
                print("✓ Credential encryption working")
            else:
                print("❌ Decryption mismatch")
        else:
            print("❌ Encryption failed")
            
    except Exception as e:
        print(f"❌ Encryption test error: {e}")
    
    # Success summary
    print_header("✅ Setup Complete!")
    print("\nYour system is ready. Next steps:\n")
    print("1. Start the application:")
    print("   python app.py\n")
    print("2. Open your browser:")
    print("   http://localhost:5000\n")
    print("3. Create a new account and test file upload\n")
    print("4. Check S3 bucket to see encrypted files:")
    print(f"   aws s3 ls s3://{S3_BUCKET_NAME}/ --recursive\n")
    print("5. Monitor IAM users:")
    print("   aws iam list-users | grep app-user-\n")
    print("\n📖 Documentation:")
    print("   - IAM_SETUP_GUIDE.md - Complete setup guide")
    print("   - IAM_IMPLEMENTATION_SUMMARY.md - Technical details")
    print("   - aws_config_template.txt - Configuration reference")
    print("\n🔒 Remember to change encryption keys in production!")
    print("   - iam_manager.py (lines 9-12)")
    print("   - credential_manager.py (line 14)")
    print("   - app.py (line 102, line 99)")
    
if __name__ == "__main__":
    main()
