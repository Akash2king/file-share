import boto3
import json
from iam_manager import get_or_create_global_abac_policy, iam_client, S3_BUCKET_NAME

def update_policy_to_latest_version():
    """Update the existing ABAC policy to the latest version with fixed ListBucket"""
    try:
        policy_arn = get_or_create_global_abac_policy()
        print(f"Updating policy: {policy_arn}")
        
        # New policy document with fixed ListBucket permission
        new_policy_document = {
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
        
        # Delete old non-default versions to make room for new one (max 5 versions)
        print("Cleaning up old policy versions...")
        versions = iam_client.list_policy_versions(PolicyArn=policy_arn)['Versions']
        non_default_versions = [v for v in versions if not v['IsDefaultVersion']]
        
        for version in non_default_versions:
            try:
                iam_client.delete_policy_version(
                    PolicyArn=policy_arn,
                    VersionId=version['VersionId']
                )
                print(f"  ✓ Deleted version {version['VersionId']}")
            except Exception as e:
                print(f"  ⚠ Could not delete {version['VersionId']}: {e}")
        
        # Create new version as default
        print("\nCreating new policy version...")
        iam_client.create_policy_version(
            PolicyArn=policy_arn,
            PolicyDocument=json.dumps(new_policy_document),
            SetAsDefault=True
        )
        
        print("\n✅ Policy updated successfully!")
        print("\nChanges:")
        print("  • Removed prefix condition from ListBucket")
        print("  • Users can now list bucket root to navigate to their folders")
        print("  • Tag-based isolation still enforced on GetObject")
        print("\nUsers should now be able to:")
        print("  ✓ Open bucket in AWS Console without errors")
        print("  ✓ See folder structure (all user folders)")
        print("  ✓ Download ONLY their own tagged files")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    update_policy_to_latest_version()
