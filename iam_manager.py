"""
IAM User Management for S3 Per-User Access
Creates and manages IAM users with isolated S3 bucket access
"""

import boto3
import json
import secrets
import os
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# AWS Configuration - Loaded from environment variables
AWS_ADMIN_ACCESS_KEY = os.getenv('AWS_ADMIN_ACCESS_KEY')
AWS_ADMIN_SECRET_KEY = os.getenv('AWS_ADMIN_SECRET_KEY')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'my-storage-backup-sri')

# Initialize AWS clients with admin credentials
iam_client = boto3.client(
    'iam',
    aws_access_key_id=AWS_ADMIN_ACCESS_KEY,
    aws_secret_access_key=AWS_ADMIN_SECRET_KEY,
    region_name=AWS_REGION
)

s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ADMIN_ACCESS_KEY,
    aws_secret_access_key=AWS_ADMIN_SECRET_KEY,
    region_name=AWS_REGION
)

def get_or_create_global_abac_policy():
    """Creates a single managed policy for all app users using ABAC (Tag-Based Isolation)"""
    policy_name = "SecureFileShare-ABAC-Policy"
    
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AllowConsoleListBuckets",
                "Effect": "Allow",
                "Action": [
                    "s3:ListAllMyBuckets",
                    "s3:GetBucketLocation"
                ],
                "Resource": "*"
            },
            {
                "Sid": "AllowListBucketAtRoot",
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": f"arn:aws:s3:::{S3_BUCKET_NAME}"
            },
            {
                "Sid": "AllowReadOwnTaggedObjects",
                "Effect": "Allow",
                "Action": [
                    "s3:GetObject",
                    "s3:GetObjectVersion",
                    "s3:GetObjectTagging"
                ],
                "Resource": f"arn:aws:s3:::{S3_BUCKET_NAME}/*",
                "Condition": {
                    "StringEquals": {
                        "s3:ExistingObjectTag/Owner": "${aws:username}"
                    }
                }
            }
        ]
    }
    
    try:
        # Get account ID for ARN
        account_id = iam_client.get_user()['User']['Arn'].split(':')[4]
        policy_arn = f"arn:aws:iam::{account_id}:policy/{policy_name}"
        
        try:
            response = iam_client.create_policy(
                PolicyName=policy_name,
                PolicyDocument=json.dumps(policy_document),
                Description="Global Read-Only S3 policy with ABAC tag-based user isolation"
            )
            print(f"Created global ABAC policy: {policy_arn}")
            return response['Policy']['Arn']
        except iam_client.exceptions.EntityAlreadyExistsException:
            print(f"Global ABAC policy already exists: {policy_arn}")
            return policy_arn
            
    except Exception as e:
        print(f"Error creating global ABAC policy: {e}")
        return None

def ensure_s3_bucket_exists():
    """Create S3 bucket if it doesn't exist"""
    try:
        s3_client.head_bucket(Bucket=S3_BUCKET_NAME)
        print(f"Bucket {S3_BUCKET_NAME} already exists")
    except ClientError:
        try:
            if AWS_REGION == 'us-east-1':
                s3_client.create_bucket(Bucket=S3_BUCKET_NAME)
            else:
                s3_client.create_bucket(
                    Bucket=S3_BUCKET_NAME,
                    CreateBucketConfiguration={'LocationConstraint': AWS_REGION}
                )
            print(f"Created bucket {S3_BUCKET_NAME}")
        except Exception as e:
            print(f"Error creating bucket: {e}")
            return False
    return True

def create_iam_user_for_app_user(username):
    """
    Create an IAM user with S3 access restricted to their own folder and console access
    
    Args:
        username: The application username (will be used as IAM username prefix)
    
    Returns:
        dict: {'access_key_id': str, 'secret_access_key': str, 'console_password': str, 'iam_username': str} or None on error
    """
    iam_username = f"app-user-{username}"
    
    try:
        # Step 1: Create IAM user with ABAC tags
        try:
            iam_client.create_user(
                UserName=iam_username,
                Tags=[
                    {'Key': 'ManagedBy', 'Value': 'SecureFileShareApp'},
                    {'Key': 'AppUsername', 'Value': username},
                    {'Key': 'Owner', 'Value': iam_username}  # ABAC tag for isolation
                ]
            )
            print(f"Created IAM user: {iam_username}")
        except iam_client.exceptions.EntityAlreadyExistsException:
            print(f"IAM user {iam_username} already exists")
        
        # Step 2: Create access keys for programmatic access
        response = iam_client.create_access_key(UserName=iam_username)
        access_key_id = response['AccessKey']['AccessKeyId']
        secret_access_key = response['AccessKey']['SecretAccessKey']
        
        # Step 3: Generate random password for console access
        console_password = secrets.token_urlsafe(16)
        
        # Step 4: Create login profile for console access
        try:
            iam_client.create_login_profile(
                UserName=iam_username,
                Password=console_password,
                PasswordResetRequired=False
            )
            print(f"Created console login profile for {iam_username}")
        except iam_client.exceptions.EntityAlreadyExistsException:
            print(f"Login profile already exists for {iam_username}")
            # Update existing password
            iam_client.update_login_profile(
                UserName=iam_username,
                Password=console_password,
                PasswordResetRequired=False
            )
            print(f"Updated console password for {iam_username}")
        
        # Step 3: Attach policy for S3 access to user's folder only
        # Attach global ABAC policy instead of inline policy
        policy_arn = get_or_create_global_abac_policy()
        if policy_arn:
            try:
                iam_client.attach_user_policy(
                    UserName=iam_username,
                    PolicyArn=policy_arn
                )
                print(f"Attached global ABAC policy to {iam_username}")
            except Exception as e:
                print(f"Warning: Could not attach policy: {e}")
        else:
            print(f"Error: Could not create/retrieve global ABAC policy")
        
        return {
            'access_key_id': access_key_id,
            'secret_access_key': secret_access_key,
            'iam_username': iam_username,
            'console_password': console_password
        }
        
    except Exception as e:
        print(f"Error creating IAM user: {e}")
        return None

def delete_iam_user_for_app_user(username):
    """
    Delete IAM user and all associated resources
    
    Args:
        username: The application username
    
    Returns:
        bool: True if successful, False otherwise
    """
    iam_username = f"app-user-{username}"
    
    try:
        # Step 1: Delete console login profile
        try:
            iam_client.delete_login_profile(UserName=iam_username)
            print(f"Deleted login profile for {iam_username}")
        except iam_client.exceptions.NoSuchEntityException:
            print(f"No login profile found for {iam_username}")
        except Exception as e:
            print(f"Error deleting login profile: {e}")
        
        # Step 2: Delete inline policies
        try:
            policies = iam_client.list_user_policies(UserName=iam_username)
            for policy_name in policies['PolicyNames']:
                iam_client.delete_user_policy(
                    UserName=iam_username,
                    PolicyName=policy_name
                )
                print(f"Deleted policy {policy_name}")
        except Exception as e:
            print(f"Error deleting policies: {e}")
        
        # Step 2: Delete access keys
        try:
            keys = iam_client.list_access_keys(UserName=iam_username)
            for key in keys['AccessKeyMetadata']:
                iam_client.delete_access_key(
                    UserName=iam_username,
                    AccessKeyId=key['AccessKeyId']
                )
                print(f"Deleted access key {key['AccessKeyId']}")
        except Exception as e:
            print(f"Error deleting access keys: {e}")
        
        # Step 3: Delete IAM user
        iam_client.delete_user(UserName=iam_username)
        print(f"Deleted IAM user {iam_username}")
        
        return True
        
    except Exception as e:
        print(f"Error deleting IAM user: {e}")
        return False

def delete_user_s3_files(username):
    """
    Delete all files in user's S3 folder
    
    Args:
        username: The application username
    
    Returns:
        bool: True if successful
    """
    try:
        prefix = f"{username}/"
        
        # List all objects with the user's prefix
        paginator = s3_client.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=S3_BUCKET_NAME, Prefix=prefix)
        
        objects_to_delete = []
        for page in pages:
            if 'Contents' in page:
                for obj in page['Contents']:
                    objects_to_delete.append({'Key': obj['Key']})
        
        # Delete objects in batches
        if objects_to_delete:
            s3_client.delete_objects(
                Bucket=S3_BUCKET_NAME,
                Delete={'Objects': objects_to_delete}
            )
            print(f"Deleted {len(objects_to_delete)} files for user {username}")
        
        return True
        
    except Exception as e:
        print(f"Error deleting S3 files: {e}")
        return False

def rotate_user_credentials(username):
    """
    Rotate IAM credentials for a user (create new key, delete old)
    
    Args:
        username: The application username
    
    Returns:
        dict: New credentials or None on error
    """
    iam_username = f"app-user-{username}"
    
    try:
        # List existing access keys
        keys = iam_client.list_access_keys(UserName=iam_username)
        
        # Create new access key
        response = iam_client.create_access_key(UserName=iam_username)
        new_access_key_id = response['AccessKey']['AccessKeyId']
        new_secret_access_key = response['AccessKey']['SecretAccessKey']
        
        # Delete old access keys
        for key in keys['AccessKeyMetadata']:
            iam_client.delete_access_key(
                UserName=iam_username,
                AccessKeyId=key['AccessKeyId']
            )
            print(f"Deleted old access key {key['AccessKeyId']}")
        
        print(f"Rotated credentials for {iam_username}")
        
        return {
            'access_key_id': new_access_key_id,
            'secret_access_key': new_secret_access_key
        }
        
    except Exception as e:
        print(f"Error rotating credentials: {e}")
        return None

def get_user_s3_client(access_key_id, secret_access_key):
    """
    Create an S3 client with user-specific credentials
    
    Args:
        access_key_id: User's AWS access key ID
        secret_access_key: User's AWS secret access key
    
    Returns:
        boto3.client: S3 client configured with user credentials
    """
    return boto3.client(
        's3',
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name=AWS_REGION
    )

def test_user_access(username, access_key_id, secret_access_key):
    """
    Test if user can access their folder and cannot access others
    
    Args:
        username: The application username
        access_key_id: User's AWS access key ID
        secret_access_key: User's AWS secret access key
    
    Returns:
        bool: True if access is correctly configured
    """
    user_s3 = get_user_s3_client(access_key_id, secret_access_key)
    
    try:
        # Test 1: Can list their own folder
        user_s3.list_objects_v2(
            Bucket=S3_BUCKET_NAME,
            Prefix=f"{username}/"
        )
        print(f"✓ User can list their own folder")
        
        # Test 2: Can upload to their own folder
        test_key = f"{username}/test-file.txt"
        user_s3.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=test_key,
            Body=b"Test content"
        )
        print(f"✓ User can upload to their own folder")
        
        # Test 3: Can delete from their own folder
        user_s3.delete_object(
            Bucket=S3_BUCKET_NAME,
            Key=test_key
        )
        print(f"✓ User can delete from their own folder")
        
        # Test 4: Cannot access another user's folder (should fail)
        try:
            user_s3.put_object(
                Bucket=S3_BUCKET_NAME,
                Key="other-user/test.txt",
                Body=b"Unauthorized"
            )
            print(f"✗ User can access other folders (SECURITY ISSUE!)")
            return False
        except ClientError:
            print(f"✓ User cannot access other folders")
        
        return True
        
    except Exception as e:
        print(f"✗ Access test failed: {e}")
        return False

if __name__ == "__main__":
    # Example usage
    print("IAM User Management for S3")
    print("=" * 50)
    
    # Ensure bucket exists
    ensure_s3_bucket_exists()
    
    # Test with a sample user
    test_username = "testuser"
    
    print(f"\nCreating IAM user for: {test_username}")
    creds = create_iam_user_for_app_user(test_username)
    
    if creds:
        print(f"\nCredentials created:")
        print(f"Access Key ID: {creds['access_key_id']}")
        print(f"Secret Access Key: {creds['secret_access_key'][:10]}...")
        
        print(f"\nTesting access...")
        test_user_access(test_username, creds['access_key_id'], creds['secret_access_key'])
        
        print(f"\nTo delete this user, uncomment the following:")
        # delete_iam_user_for_app_user(test_username)
        # delete_user_s3_files(test_username)
