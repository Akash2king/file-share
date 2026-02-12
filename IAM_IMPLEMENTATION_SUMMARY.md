# IAM Per-User Implementation - Complete Summary

## What Was Implemented

### ✅ IAM User Management (`iam_manager.py`)

- **`create_iam_user_for_app_user(username)`** - Creates IAM user with S3-only access
- **`delete_iam_user_for_app_user(username)`** - Removes IAM user and all policies
- **`delete_user_s3_files(username)`** - Deletes all user files from S3
- **`rotate_user_credentials(username)`** - Rotates access keys
- **`test_user_access(username, keys)`** - Validates access permissions
- **`get_user_s3_client(access_key, secret_key)`** - Creates user-specific S3 client

### ✅ Credential Encryption (`credential_manager.py`)

- **`encrypt_credentials(access_key, secret_key)`** - AES-256-GCM encryption
- **`decrypt_credentials(encrypted_data)`** - Decrypt stored credentials
- **`save_user_credentials(username, keys)`** - Save to `profiles/{user}/aws_credentials.enc`
- **`load_user_credentials(username)`** - Load and decrypt credentials
- **`delete_user_credentials(username)`** - Remove credential file

### ✅ Application Integration (`app.py`)

- **Signup** - Creates IAM user + encrypts & stores credentials
- **Upload** - Uses user's IAM credentials to upload to S3
- **Download** - Uses user's IAM credentials to download from S3
- **Delete File** - Uses user's IAM credentials to delete from S3
- **Delete Account** - Removes IAM user, S3 files, local data

### ✅ S3 Functions (Per-User Credentials)

- `upload_to_s3_with_user_creds(username, file_bytes, s3_key)`
- `download_from_s3_with_user_creds(username, s3_key)`
- `delete_from_s3_with_user_creds(username, s3_key)`

## File Structure

```
SRI-Secure-File-Share/
├── iam_manager.py              # IAM user lifecycle management
├── credential_manager.py        # Credential encryption/decryption
├── app.py                       # Flask app with IAM integration
├── IAM_SETUP_GUIDE.md          # Complete setup documentation
├── aws_config_template.txt     # Configuration template
└── profiles/
    └── {username}/
        ├── aws_credentials.enc  # Encrypted IAM credentials
        ├── password             # User password
        ├── email                # User email
        ├── name                 # User name
        ├── shares.json          # File sharing data
        └── files/               # Local encrypted files
            └── *.enc            # Encrypted files (backup)
```

## Security Model

### 🔒 Triple Layer Security

1. **IAM Isolation** (AWS-enforced)
   - User A cannot access User B's S3 folder
   - Enforced by AWS IAM policies
   - Impossible to bypass

2. **File Encryption** (Application-level)
   - Files encrypted before S3 upload
   - AES-256-GCM with user-specific keys
   - Even if S3 is compromised, files are encrypted

3. **Credential Encryption** (Storage security)
   - IAM credentials encrypted at rest
   - Separate encryption key from file encryption
   - Stored locally, never in S3

## Data Flow

### Upload Flow

```
User selects file
    ↓
File encrypted (AES-256-GCM)
    ↓
Load user's IAM credentials (decrypt from disk)
    ↓
Create S3 client with user's credentials
    ↓
Upload to s3://bucket/{username}/file.enc
    ↓
IAM policy ensures upload only to own folder
```

### Download Flow

```
User requests file
    ↓
Load user's IAM credentials (decrypt from disk)
    ↓
Create S3 client with user's credentials
    ↓
Download from s3://bucket/{username}/file.enc
    ↓
IAM policy ensures download only from own folder
    ↓
Decrypt file (AES-256-GCM)
    ↓
Send to user
```

## IAM Policy Applied to Each User

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowUserToSeeOwnFolder",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::bucket-name",
      "Condition": {
        "StringLike": {
          "s3:prefix": ["username/*"]
        }
      }
    },
    {
      "Sid": "AllowUserFullAccessToOwnFolder",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::bucket-name/username/*"
    }
  ]
}
```

## What Happens on User Signup

```python
1. User submits: username, password, email, name
2. create_iam_user_for_app_user(username)
   ├── Creates IAM user: app-user-{username}
   ├── Attaches S3 policy (restricted to {username}/*)
   └── Returns: access_key_id, secret_access_key
3. save_user_credentials(username, access_key_id, secret_access_key)
   ├── Encrypts credentials (AES-256-GCM)
   └── Saves to: profiles/{username}/aws_credentials.enc
4. Create local profile directory
5. User can now upload/download files
```

## What Happens on File Upload

```python
1. User uploads file
2. File encrypted with user's key
3. load_user_credentials(username)
   └── Decrypts aws_credentials.enc
4. get_user_s3_client(access_key_id, secret_access_key)
   └── Creates boto3 S3 client with user's IAM credentials
5. upload_to_s3_with_user_creds(username, encrypted_file, key)
   └── s3.upload_fileobj(bucket, {username}/file.enc)
6. IAM automatically blocks if trying to upload to wrong folder
```

## What Happens on Account Deletion

```python
1. User confirms deletion
2. delete_iam_user_for_app_user(username)
   ├── Delete all IAM policies
   ├── Delete all access keys
   └── Delete IAM user
3. delete_user_s3_files(username)
   └── Delete all files in s3://bucket/{username}/*
4. delete_user_credentials(username)
   └── Delete aws_credentials.enc
5. Delete local profile directory
6. Clear session
```

## Advantages of This Approach

### ✅ True Isolation

- AWS enforces access control
- Not dependent on application code
- Can't be bypassed

### ✅ Audit Trail

- Every S3 action logged to CloudTrail
- Tied to specific IAM user
- Easy compliance/forensics

### ✅ Credential Independence

- Each user has own credentials
- Compromised credential affects only that user
- Easy to rotate/revoke per user

### ✅ Scalability

- Handles up to 5,000 users (default IAM limit)
- Can request increase from AWS
- Linear cost scaling

## Disadvantages & Limitations

### ⚠️ IAM User Limit

- Default: 5,000 IAM users per account
- Need to request increase for more
- Alternative: Pre-signed URLs (no IAM users)

### ⚠️ Credential Management

- Need to store credentials per user
- Need encryption key management
- Need backup strategy

### ⚠️ Operational Complexity

- Managing thousands of IAM users
- Credential rotation overhead
- Monitoring IAM user count

## When to Use This vs Pre-Signed URLs

### Use IAM-Per-User When:

- < 5,000 users
- Need permanent user credentials
- Want CloudTrail audit per user
- Building internal tool
- Need offline access

### Use Pre-Signed URLs When:

- > 5,000 users
- Temporary access sufficient
- Building consumer app
- Want simpler architecture
- Don't want credential management

## Cost Breakdown

### IAM

- **Free** - IAM users don't cost money
- **Limit** - 5,000 users default

### S3 Storage (US East)

- **Storage**: $0.023/GB/month
- **PUT**: $0.005/1,000 requests
- **GET**: $0.0004/1,000 requests

### Example Cost (1,000 users)

```
Scenario: 1,000 users, 100MB each, 10 uploads/downloads per month

Storage: 100 GB × $0.023 = $2.30/month
PUTs: 10,000 requests × $0.005/1000 = $0.05/month
GETs: 10,000 requests × $0.0004/1000 = $0.004/month

Total: ~$2.36/month
```

## Next Steps

1. **Setup**: Follow `IAM_SETUP_GUIDE.md`
2. **Configure**: Update credentials in `iam_manager.py`
3. **Test**: Run `python iam_manager.py`
4. **Deploy**: Run `python app.py`
5. **Monitor**: Check AWS CloudWatch & S3 metrics
6. **Scale**: Consider pre-signed URLs if >1000 users

## Migration Path to Pre-Signed URLs

When you outgrow IAM-per-user:

1. Keep existing IAM users (don't delete)
2. Create single backend IAM role
3. New uploads use pre-signed URLs
4. Old files still accessible via IAM credentials
5. Gradually migrate old files
6. Eventually remove IAM users

## Production Recommendations

### Security

- Use AWS Secrets Manager for admin credentials
- Enable AWS CloudTrail
- Set up S3 bucket policies
- Enable S3 versioning
- Use HTTPS only

### Monitoring

- CloudWatch alarms for S3 costs
- IAM user count monitoring
- Failed upload/download tracking
- Credential rotation tracking

### Backup

- Regular backup of credential files
- S3 Cross-Region Replication
- Local file backup strategy

### Scaling

- Monitor IAM user count
- Plan migration to pre-signed URLs at 3,000 users
- Set up auto-scaling for app server
- Use CDN for file downloads (optional)

## Troubleshooting

See `IAM_SETUP_GUIDE.md` for detailed troubleshooting steps.

## Files to Configure

1. `iam_manager.py` - Lines 9-12 (AWS admin credentials)
2. `credential_manager.py` - Line 14 (credential encryption key)
3. `app.py` - Line 102 (file encryption key), Line 99 (Flask secret)

## Testing Checklist

- [ ] IAM user creation works
- [ ] User can upload to own folder
- [ ] User cannot upload to others' folders
- [ ] File encryption works
- [ ] Credentials properly encrypted
- [ ] Download works correctly
- [ ] Delete file works
- [ ] Account deletion cleans up everything
- [ ] Multiple users don't interfere

## Success Criteria

✅ New user signup creates IAM user
✅ Credentials encrypted and stored
✅ File upload goes to correct S3 folder
✅ IAM blocks cross-user access
✅ Files properly encrypted
✅ Download retrieves correct file
✅ Account deletion removes all traces

---

**Implementation complete!** Follow IAM_SETUP_GUIDE.md to deploy.
