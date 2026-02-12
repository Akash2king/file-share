# IAM Per-User S3 Access - Setup Guide

## Overview

This implementation creates a dedicated IAM user for each application user with isolated S3 bucket access. Each user can only access their own folder: `s3://bucket-name/username/*`

## Architecture

```
User Signs Up
     ↓
IAM User Created (app-user-{username})
     ↓
IAM Policy Attached (access only to {username}/*)
     ↓
Access Keys Generated
     ↓
Credentials Encrypted & Stored
     ↓
User Uploads File
     ↓
File Encrypted Locally
     ↓
Uploaded to S3 using User's IAM Credentials
     ↓
Stored at: s3://bucket/{username}/file.enc
```

## Setup Steps

### 1. Configure AWS Admin Credentials

Edit `iam_manager.py`:

```python
# AWS Configuration - Set your admin credentials here
AWS_ADMIN_ACCESS_KEY = 'YOUR_ADMIN_AWS_ACCESS_KEY_ID'
AWS_ADMIN_SECRET_KEY = 'YOUR_ADMIN_AWS_SECRET_ACCESS_KEY'
AWS_REGION = 'us-east-1'  # Your AWS region
S3_BUCKET_NAME = 'your-app-bucket-name'  # Your S3 bucket name
```

**Important:** These are ADMIN credentials that can create IAM users. Keep them secure!

### 2. Create S3 Bucket

Option A - Use the script:

```python
python -c "from iam_manager import ensure_s3_bucket_exists; ensure_s3_bucket_exists()"
```

Option B - AWS CLI:

```bash
aws s3 mb s3://your-app-bucket-name --region us-east-1
```

Option C - AWS Console:

- Go to S3 Console
- Click "Create bucket"
- Enter bucket name
- Select region
- Create bucket

### 3. Set IAM Permissions for Admin User

Your admin AWS credentials need these permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "iam:CreateUser",
        "iam:DeleteUser",
        "iam:CreateAccessKey",
        "iam:DeleteAccessKey",
        "iam:ListAccessKeys",
        "iam:PutUserPolicy",
        "iam:DeleteUserPolicy",
        "iam:ListUserPolicies"
      ],
      "Resource": "arn:aws:iam::*:user/app-user-*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:*"],
      "Resource": [
        "arn:aws:s3:::your-app-bucket-name",
        "arn:aws:s3:::your-app-bucket-name/*"
      ]
    }
  ]
}
```

### 4. Update Encryption Keys

Edit `credential_manager.py`:

```python
CREDENTIAL_MASTER_KEY = 'YourSecureRandomKeyHere123!'
```

Edit `app.py`:

```python
ENCRYPTION_MASTER_PASSWORD = 'YourSecureFileEncryptionKeyHere456!'
app.secret_key = 'your-flask-secret-key-change-this-789!'
```

**Generate secure keys:**

```python
import secrets
print(secrets.token_urlsafe(32))  # Run this 3 times for 3 different keys
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Test IAM User Creation

```bash
python iam_manager.py
```

This will:

- Create a test IAM user
- Attach S3 policy
- Test access permissions
- Verify isolation

Expected output:

```
✓ User can list their own folder
✓ User can upload to their own folder
✓ User can delete from their own folder
✓ User cannot access other folders
```

### 7. Run the Application

```bash
python app.py
```

Visit: `http://localhost:5000`

## How It Works

### User Signup Flow

1. **User submits registration form**
2. **IAM user created**: `app-user-{username}`
3. **Policy attached**:
   ```json
   {
     "Statement": [
       {
         "Effect": "Allow",
         "Action": "s3:ListBucket",
         "Resource": "arn:aws:s3:::bucket",
         "Condition": {
           "StringLike": { "s3:prefix": ["username/*"] }
         }
       },
       {
         "Effect": "Allow",
         "Action": "s3:*",
         "Resource": "arn:aws:s3:::bucket/username/*"
       }
     ]
   }
   ```
4. **Access keys generated**
5. **Credentials encrypted** using AES-256-GCM
6. **Stored locally**: `profiles/{username}/aws_credentials.enc`

### File Upload Flow

1. User selects file
2. File encrypted with user's encryption key (AES-256-GCM)
3. User's IAM credentials loaded and decrypted
4. S3 client created with user's credentials
5. Encrypted file uploaded to: `s3://bucket/{username}/file.enc`
6. User can ONLY upload to their own folder (enforced by IAM)

### File Download Flow

1. User requests file
2. User's IAM credentials loaded
3. S3 client created with user's credentials
4. File downloaded from S3 (only works if file is in user's folder)
5. File decrypted with user's encryption key
6. Sent to user

### Account Deletion Flow

1. User confirms deletion
2. IAM policies deleted
3. IAM access keys deleted
4. IAM user deleted
5. All S3 files deleted (`username/*`)
6. Local credentials deleted
7. Local profile deleted

## Security Features

### 1. **IAM Isolation**

- Each user has dedicated IAM credentials
- Users CANNOT access other users' folders
- Enforced by AWS IAM (not application logic)

### 2. **Double Encryption**

- Files encrypted before upload (AES-256-GCM)
- AWS credentials encrypted at rest (AES-256-GCM)
- Different encryption keys for files vs credentials

### 3. **Credential Management**

- Admin credentials never exposed to users
- User credentials encrypted before storage
- Credentials automatically rotated (optional)

### 4. **Audit Trail**

- AWS CloudTrail logs all S3 access
- Each action tied to specific IAM user
- Easy to track who accessed what

## Cost Considerations

### IAM Users

- **Free** - No charge for IAM users
- **Limit** - 5,000 IAM users per AWS account (default)
- **Request increase** if you need more

### S3 Storage

- **Standard**: $0.023 per GB/month (first 50 TB)
- **PUT requests**: $0.005 per 1,000 requests
- **GET requests**: $0.0004 per 1,000 requests

### Example:

- 1,000 users
- 100 MB average per user
- 100 GB total storage: **$2.30/month**

## Monitoring

### Check IAM Users

```bash
aws iam list-users | grep "app-user-"
```

### Check S3 Usage

```bash
aws s3 ls s3://your-app-bucket-name/ --recursive --human-readable --summarize
```

### Test User Access

```python
from iam_manager import test_user_access, load_user_credentials

username = "testuser"
creds = load_user_credentials(username)
test_user_access(username, creds['access_key_id'], creds['secret_access_key'])
```

## Credential Rotation

To rotate a user's credentials:

```python
from iam_manager import rotate_user_credentials
from credential_manager import save_user_credentials

username = "someuser"
new_creds = rotate_user_credentials(username)
if new_creds:
    save_user_credentials(username, new_creds['access_key_id'], new_creds['secret_access_key'])
```

## Troubleshooting

### Issue: "Access Denied" when uploading

**Solution**: Check user's IAM policy is correctly attached

```bash
aws iam list-user-policies --user-name app-user-{username}
```

### Issue: "No credentials found for user"

**Solution**: User's credentials file missing or corrupted

```bash
# Check if file exists
ls profiles/{username}/aws_credentials.enc

# Recreate credentials
python -c "from iam_manager import rotate_user_credentials; rotate_user_credentials('{username}')"
```

### Issue: "Bucket does not exist"

**Solution**: Create the S3 bucket

```bash
aws s3 mb s3://your-app-bucket-name --region us-east-1
```

### Issue: Too many IAM users (>5000)

**Solution**:

1. Request limit increase from AWS
2. Or switch to pre-signed URL architecture (recommended for scale)

## Backup Strategy

### Backup User Credentials

```bash
# Backup all encrypted credentials
tar -czf credentials-backup-$(date +%Y%m%d).tar.gz profiles/*/aws_credentials.enc
```

### Restore Credentials

```bash
tar -xzf credentials-backup-YYYYMMDD.tar.gz
```

## Migration to Pre-Signed URLs

When you outgrow IAM-per-user (>1000 users), migrate to pre-signed URLs:

1. Create single IAM role for backend
2. Generate temporary pre-signed upload URLs
3. Users upload directly to S3 via URL
4. No per-user IAM credentials needed

See: `PRESIGNED_URL_MIGRATION.md` (coming soon)

## Production Checklist

- [ ] Change all encryption keys
- [ ] Use secure random strings for app.secret_key
- [ ] Enable AWS CloudTrail
- [ ] Set up S3 lifecycle policies (delete old files)
- [ ] Enable S3 versioning (optional)
- [ ] Set up CloudWatch alarms for S3 costs
- [ ] Implement credential rotation schedule
- [ ] Enable MFA for admin AWS account
- [ ] Use environment variables for secrets (not hardcoded)
- [ ] Set up regular backups
- [ ] Test account deletion flow
- [ ] Document disaster recovery procedures

## Support

For issues or questions:

1. Check AWS IAM documentation
2. Review boto3 documentation
3. Check application logs
4. Test with `iam_manager.py` standalone

## License

This implementation is part of the SRI Secure File Share project.
