import boto3
import json
from iam_manager import iam_client, s3_client, get_or_create_global_abac_policy, S3_BUCKET_NAME

def migrate_to_abac_system():
    """
    Migration script to transition from inline policies to ABAC (Tag-Based Isolation)
    
    Steps:
    1. Create global ABAC policy
    2. Attach to all users
    3. Remove old inline policies
    4. Tag existing S3 objects with Owner
    5. Add Owner tags to IAM users
    """
    try:
        print("\n=== Starting ABAC Migration ===")
        print("\nStep 1: Creating global ABAC policy...")
        policy_arn = get_or_create_global_abac_policy()
        
        if not policy_arn:
            print("ERROR: Could not create/retrieve global ABAC policy. Aborting.")
            return
        
        print(f"✅ Global ABAC Policy: {policy_arn}")
        
        print("\nStep 2: Migrating IAM users...")
        users = iam_client.list_users()
        migrated_users = []
        
        for user in users['Users']:
            iam_username = user['UserName']
            if iam_username.startswith('app-user-'):
                app_username = iam_username.replace('app-user-', '')
                print(f"\n  Processing: {iam_username}")
                
                # Attach global managed policy
                try:
                    iam_client.attach_user_policy(
                        UserName=iam_username,
                        PolicyArn=policy_arn
                    )
                    print(f"    ✓ Attached ABAC policy")
                except iam_client.exceptions.LimitExceededException:
                    print(f"    ⚠ Policy already attached")
                
                # Remove all old inline policies
                inline_policies = iam_client.list_user_policies(UserName=iam_username)
                for policy_name in inline_policies.get('PolicyNames', []):
                    iam_client.delete_user_policy(
                        UserName=iam_username,
                        PolicyName=policy_name
                    )
                    print(f"    ✓ Removed inline policy: {policy_name}")
                
                # Ensure user has Owner tag
                try:
                    iam_client.tag_user(
                        UserName=iam_username,
                        Tags=[
                            {'Key': 'Owner', 'Value': iam_username},
                            {'Key': 'ManagedBy', 'Value': 'SecureFileShareApp'},
                            {'Key': 'AppUsername', 'Value': app_username}
                        ]
                    )
                    print(f"    ✓ Tagged user with Owner={iam_username}")
                except Exception as e:
                    print(f"    ⚠ Tag update: {e}")
                
                migrated_users.append((iam_username, app_username))
        
        print(f"\n✅ Migrated {len(migrated_users)} IAM users to ABAC policy")
        
        # Step 3: Tag existing S3 objects
        print("\nStep 3: Tagging existing S3 objects for ABAC...")
        tagged_count = 0
        error_count = 0
        
        for iam_username, app_username in migrated_users:
            prefix = f"{app_username}/files/"
            print(f"\n  Tagging objects for: {app_username}")
            
            try:
                paginator = s3_client.get_paginator('list_objects_v2')
                for page in paginator.paginate(Bucket=S3_BUCKET_NAME, Prefix=prefix):
                    if 'Contents' not in page:
                        continue
                    
                    for obj in page['Contents']:
                        try:
                            s3_client.put_object_tagging(
                                Bucket=S3_BUCKET_NAME,
                                Key=obj['Key'],
                                Tagging={
                                    'TagSet': [
                                        {'Key': 'Owner', 'Value': iam_username},
                                        {'Key': 'ManagedBy', 'Value': 'SecureFileShareApp'},
                                        {'Key': 'AppUser', 'Value': app_username}
                                    ]
                                }
                            )
                            tagged_count += 1
                            print(f"    ✓ Tagged: {obj['Key']}")
                        except Exception as e:
                            error_count += 1
                            print(f"    ✗ Error tagging {obj['Key']}: {e}")
            except Exception as e:
                print(f"    ✗ Error listing objects for {app_username}: {e}")
        
        print(f"\n✅ Tagged {tagged_count} S3 objects (Errors: {error_count})")
        
        print("\n=== ABAC Migration Complete ===")
        print("\nSummary:")
        print(f"  • Single Global Policy: {policy_arn}")
        print(f"  • IAM Users Migrated: {len(migrated_users)}")
        print(f"  • S3 Objects Tagged: {tagged_count}")
        print("\nIsolation Method: Tag-Based (ABAC)")
        print("Access Model: Read-Only via AWS Console")
        print("\nUsers can now:")
        print("  ✓ See bucket list in AWS Console")
        print("  ✓ Navigate to their folder")
        print("  ✓ Download ONLY their own tagged files")
        print("  ✗ Cannot upload/delete (managed by app backend)")
        print("  ✗ Cannot see other users' files (tag mismatch)")
        
    except Exception as e:
        print(f"\nERROR during migration: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    migrate_to_abac_system()
