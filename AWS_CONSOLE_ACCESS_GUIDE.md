# AWS Console Access Guide

## Overview

Your application now includes a **AWS Console Access** tab that allows users to:

- View their IAM credentials
- Access AWS S3 Console to see their encrypted files
- Configure AWS CLI for programmatic access
- Understand how file encryption works in S3

## Features

### 1. IAM Credentials Display

Each user can view their dedicated AWS IAM credentials:

- **IAM Username**: `app-user-{username}`
- **Access Key ID**: AWS access key for authentication
- **Secret Access Key**: Hidden by default, click eye icon to reveal
- **AWS Region**: Deployment region (e.g., us-east-1)

**Security Features:**

- Secret key is blurred by default
- Click 👁️ button to show/hide
- Click 📋 button to copy to clipboard
- Green flash feedback on successful copy

### 2. S3 Console Access Instructions

Users get step-by-step instructions to:

1. Access AWS S3 Console
2. Navigate to their bucket
3. View their encrypted files

**What Users Can See:**

- ✅ Their encrypted files in S3
- ✅ File names with `.enc` extension
- ✅ Storage usage and file metadata
- ✅ Download encrypted files (unusable without decryption)

**Limitations:**

- ⚠️ Files are encrypted - cannot be opened directly from S3
- ⚠️ Must download through application to decrypt
- ⚠️ Can only access their own folder: `s3://bucket/{username}/`
- ⚠️ Read-only access via AWS Console (upload/delete only works through app)

### 3. AWS CLI Configuration

Advanced users can configure AWS CLI for programmatic access:

```bash
$ aws configure
AWS Access Key ID: [Paste from UI]
AWS Secret Access Key: [Paste from UI]
Default region name: us-east-1
Default output format: json

# List files
$ aws s3 ls s3://bucket-name/username/

# Download encrypted file
$ aws s3 cp s3://bucket-name/username/file.ext.enc ./
```

**Important Note:** Downloaded files are encrypted and cannot be opened. Use the application to download and decrypt files automatically.

## How It Works

### File Encryption Flow

1. **Upload through App:**
   - File → AES-256-GCM Encryption → Upload to S3
   - Stored as: `s3://bucket/{username}/files/{filename}.enc`

2. **View in S3 Console:**
   - User logs in with IAM credentials
   - Sees encrypted files with `.enc` extension
   - Files appear as binary/encrypted data

3. **Download through App:**
   - App loads user's IAM credentials
   - Downloads from S3 using user's access
   - Decrypts file with user's encryption key
   - Sends decrypted file to user's browser

### Security Model

**Triple-Layer Protection:**

1. **IAM Isolation** (AWS-enforced)
   - Each user has dedicated IAM user
   - Policy restricts access to only `s3://bucket/{username}/*`
   - Cannot access other users' folders

2. **File Encryption** (Application-level)
   - All files encrypted before S3 upload
   - AES-256-GCM encryption
   - Even if IAM compromised, files remain encrypted

3. **Credential Encryption** (Storage security)
   - IAM credentials encrypted at rest
   - Stored in `profiles/{username}/aws_credentials.enc`
   - Separate encryption key from file encryption

## User Experience

### Accessing the Tab

1. Sign in to your account
2. Click **AWS Console Access** tab in navigation
3. Credentials load automatically
4. Copy credentials or follow S3 Console instructions

### Viewing Files on S3

**Option 1: AWS S3 Console (Web)**

1. Go to https://console.aws.amazon.com/s3
2. Sign in with IAM credentials from the tab
3. Navigate to your bucket
4. Click on your username folder
5. See your encrypted files

**Option 2: AWS CLI (Command Line)**

```bash
# Configure once
aws configure

# List your files
aws s3 ls s3://bucket-name/username/ --recursive

# Download encrypted file (unusable without app decryption)
aws s3 cp s3://bucket-name/username/files/document.pdf.enc ./
```

## FAQ

### Can I open files downloaded from S3 Console?

**No.** Files are encrypted with AES-256-GCM. You must download through the application to get the decrypted version.

### Why do files have `.enc` extension in S3?

This indicates the file is encrypted. The application automatically adds this extension during upload and removes it during download.

### Can I upload files directly to S3?

**Not recommended.** The application expects encrypted files with specific naming. Direct S3 uploads won't be recognized or decryptable by the app.

### What if I lose my IAM credentials?

Your credentials are stored encrypted in your profile. The application automatically loads them when needed. If you need to view them again, visit the **AWS Console Access** tab.

### Can I change my AWS credentials?

Currently, credentials are generated once during account creation. Contact your administrator for credential rotation.

### Why can't I delete files in S3 Console?

Your IAM policy grants read-only access via AWS Console for security. You can upload/delete files through the application, which uses full access credentials.

## Security Best Practices

### For Users

1. **Never share your Secret Access Key**
2. **Don't commit credentials to version control**
3. **Use the blur feature when screen sharing**
4. **Only copy credentials when needed**
5. **Clear clipboard after use**

### For Administrators

1. **Enable AWS CloudTrail** - Audit all S3 access
2. **Monitor IAM users** - Check for unusual activity
3. **Rotate credentials periodically** - Use rotation feature
4. **Set S3 lifecycle policies** - Auto-delete old files
5. **Enable MFA for admin account** - Extra security layer

## Technical Details

### IAM Policy Template

Each user gets this IAM policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket"],
      "Resource": "arn:aws:s3:::bucket-name",
      "Condition": {
        "StringLike": {
          "s3:prefix": "username/*"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::bucket-name/username/*"
    }
  ]
}
```

**Permissions Breakdown:**

- `s3:ListBucket` - View files in bucket (restricted to user's prefix)
- `s3:GetObject` - Download files
- `s3:PutObject` - Upload files
- `s3:DeleteObject` - Delete files
- **Scope**: Only `username/*` folder

### API Endpoint

**GET** `/api/get-aws-credentials`

**Authentication**: Session-based (must be logged in)

**Response:**

```json
{
  "success": true,
  "iam_username": "app-user-john",
  "access_key_id": "AKIAIOSFODNN7EXAMPLE",
  "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
  "region": "us-east-1"
}
```

## Troubleshooting

### "No AWS credentials found"

**Solution:** Your account was created before IAM integration. Contact administrator to create IAM user for your account.

### "Access Denied" when accessing S3

**Solution:**

1. Verify you're using the correct credentials
2. Check you're accessing your own folder
3. Ensure bucket name is correct
4. Wait 30 seconds (IAM propagation delay)

### "Invalid Access Key ID"

**Solution:**

1. Copy credentials again from the UI
2. Wait 5-10 seconds for AWS propagation
3. Try refreshing the page
4. Contact administrator if persistent

### Files not appearing in S3 Console

**Solution:**

1. Check you're in the correct region
2. Navigate to your username folder
3. Look in `files/` subfolder
4. Refresh the S3 Console

## Support

For issues or questions:

1. Check this documentation
2. Review `IAM_SETUP_GUIDE.md`
3. Check application logs
4. Contact your system administrator

---

**Last Updated:** February 12, 2026  
**Feature Version:** 1.0  
**Compatibility:** Requires IAM-per-user implementation
