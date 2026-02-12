# SRI Secure File Share

**Enterprise-grade secure file storage with AWS S3 integration and per-user IAM isolation**

## 🔐 Security Features

- **AES-256-GCM File Encryption** - All files encrypted before upload
- **Per-User IAM Credentials** - Each user gets isolated AWS IAM access
- **AWS-Enforced Isolation** - Users cannot access other users' files (IAM policy enforced)
- **Double Encryption** - Files encrypted + IAM credentials encrypted at rest
- **CloudTrail Audit** - Complete audit trail for compliance
- **Upload Progress Tracking** - Real-time upload feedback with progress bar
- **S3 Cloud Storage** - Scalable, durable cloud storage

## 📋 Features

### File Management

- Upload files with encryption
- Download encrypted files
- Delete files (local + S3)
- File preview (images, PDFs, videos)
- File sharing with permissions (view/edit)
- Storage usage tracking

### Security & Access Control

- **IAM-per-user model**: Each user gets dedicated AWS IAM credentials
- **S3 bucket isolation**: Users can only access `s3://bucket/{username}/*`
- **Encrypted credentials**: IAM keys encrypted with AES-256-GCM
- **Automatic cleanup**: Account deletion removes IAM user + S3 files
- **AWS Console Access**: Users can sign in to AWS Console to view their encrypted S3 files

### User Experience

- Modern, responsive UI
- Real-time upload progress
- Success/error notifications
- File selection preview
- Smooth animations
- **AWS Console Access** - View IAM credentials and access S3 Console

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/your-repo/SRI-Secure-File-Share.git
cd SRI-Secure-File-Share
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file with your secrets:

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your actual credentials
# Required variables:
# - AWS_ADMIN_ACCESS_KEY: Your AWS IAM admin access key
# - AWS_ADMIN_SECRET_KEY: Your AWS IAM admin secret key
# - AWS_REGION: AWS region (default: us-east-1)
# - S3_BUCKET_NAME: Your S3 bucket name
# - FLASK_SECRET_KEY: Flask session secret (generate with: python -c "import secrets; print(secrets.token_urlsafe(32))")
# - ENCRYPTION_MASTER_PASSWORD: Master encryption key (generate with: python -c "import secrets; print(secrets.token_urlsafe(32))")
```

**Security Note:** Never commit the `.env` file to version control. It's already included in `.gitignore`.

### 3. Run the Application

```bash
python app.py
```

Expected output:

```
✓ AWS credentials configured
✓ S3 bucket ready
✓ IAM user created
✓ All access tests passed!
✓ Credential encryption working
```

### 5. Run Application

```bash
python app.py
```

Visit: **http://localhost:5000**

## 📚 Documentation

| File                              | Description                                     |
| --------------------------------- | ----------------------------------------------- |
| **IAM_SETUP_GUIDE.md**            | Complete setup & configuration guide            |
| **IAM_IMPLEMENTATION_SUMMARY.md** | Technical architecture & implementation details |
| **AWS_CONSOLE_ACCESS_GUIDE.md**   | Guide for AWS Console Access feature            |
| **ARCHITECTURE_DIAGRAM.txt**      | Visual system architecture                      |
| **aws_config_template.txt**       | Configuration template & checklist              |
| **UPLOAD_UX_IMPLEMENTATION.md**   | Upload progress UX documentation                |

## 🏗️ Architecture

```
User Signup → Create IAM User → Encrypt Credentials → Store Locally
                     ↓
File Upload → Encrypt File → Load User IAM Creds → Upload to S3/{username}/
                     ↓
File Download → Load User IAM Creds → Download from S3 → Decrypt → Send
```

### Key Components

1. **iam_manager.py** - IAM user lifecycle (create, delete, rotate)
2. **credential_manager.py** - Credential encryption/decryption
3. **app.py** - Flask application with S3 integration
4. **quickstart.py** - Automated setup testing

## 🔑 Security Model

### Triple-Layer Security

1. **IAM Isolation** (AWS-enforced)
   - User A cannot access User B's S3 folder
   - Enforced by AWS IAM policies
   - Impossible to bypass

2. **File Encryption** (Application-level)
   - Files encrypted before S3 upload
   - AES-256-GCM with user-specific keys
   - Even if S3 compromised, files encrypted

3. **Credential Encryption** (Storage security)
   - IAM credentials encrypted at rest
   - Separate encryption key from files
   - Never stored in plaintext

## 💰 Cost Estimation

**Example: 1,000 users, 100MB each**

- IAM Users: **Free** (up to 5,000)
- S3 Storage (100GB): **$2.30/month**
- S3 Requests: **~$0.05/month**
- **Total: ~$2.36/month**

## 📊 Scalability

- **Current**: Up to 5,000 users (IAM limit)
- **Migration Path**: Pre-signed URLs for >5,000 users
- **S3 Storage**: Unlimited
- **Throughput**: Auto-scaling

## 🛠️ Technology Stack

- **Backend**: Flask (Python 3.6+)
- **Cloud**: AWS S3 + IAM
- **Encryption**: AES-256-GCM (cryptography library)
- **AWS SDK**: boto3
- **Frontend**: HTML5, CSS3, JavaScript

## 📦 Project Structure

```
SRI-Secure-File-Share/
├── app.py                       # Main Flask application
├── iam_manager.py               # IAM user management
├── credential_manager.py        # Credential encryption
├── quickstart.py                # Setup testing script
├── requirements.txt             # Python dependencies
├── profiles/                    # User data storage
│   └── {username}/
│       ├── aws_credentials.enc  # Encrypted IAM credentials
│       ├── files/               # Local file backup
│       └── shares.json          # File sharing metadata
├── static/                      # CSS, JS, images
│   └── script/
│       └── upload-progress.js   # Upload progress tracking
└── template/                    # HTML templates
    └── dashboard.html           # Main UI
```

## 🧪 Testing

### Test IAM Setup

```bash
python iam_manager.py
```

### Test Encryption

```bash
python credential_manager.py
```

### Full System Test

```bash
python quickstart.py
```

## 🔄 Account Lifecycle

### Signup

1. Create local profile
2. Create IAM user (`app-user-{username}`)
3. Generate access keys
4. Encrypt & store credentials

### Usage

1. Load encrypted IAM credentials
2. Create S3 client with user's keys
3. Upload/download/delete files
4. IAM enforces folder isolation

### Deletion

1. Delete IAM policies
2. Delete access keys
3. Delete IAM user
4. Delete S3 files
5. Delete local data

## ⚠️ Important Notes

### Production Deployment

- **Change all encryption keys** (don't use defaults!)
- **Use environment variables** for secrets
- **Enable AWS CloudTrail** for auditing
- **Set up S3 lifecycle policies** (auto-delete old files)
- **Enable S3 versioning** (optional)
- **Use HTTPS only**
- **Implement rate limiting**

### AWS Permissions Required

Admin credentials need:

- `iam:CreateUser`, `iam:DeleteUser`
- `iam:CreateAccessKey`, `iam:DeleteAccessKey`
- `iam:PutUserPolicy`, `iam:DeleteUserPolicy`
- `s3:*` on your bucket

## 🐛 Troubleshooting

### "Access Denied" on upload

→ Check IAM policy attached to user

### "No credentials found"

→ Re-run: `python iam_manager.py`

### "Bucket does not exist"

→ Create bucket: `aws s3 mb s3://your-bucket-name`

See **IAM_SETUP_GUIDE.md** for detailed troubleshooting.

## 📈 Monitoring

```bash
# Check IAM users
aws iam list-users | grep app-user-

# Check S3 usage
aws s3 ls s3://your-bucket/ --recursive --summarize

# View CloudTrail logs
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=app-user-alice
```

## 🚧 Roadmap

- [ ] Credential rotation scheduler
- [ ] Pre-signed URL migration path
- [ ] Mobile app support
- [ ] Folder organization
- [ ] File versioning UI
- [ ] Admin dashboard
- [ ] Usage analytics

## 📄 License

This project implements secure file storage with AWS integration for educational purposes.

## 🤝 Contributing

Contributions welcome! Please read the setup guides first.

## 📞 Support

- Read: `IAM_SETUP_GUIDE.md`
- Test: `python quickstart.py`
- Debug: Check application logs

````

### For Linux

1) Open terminal in the respective folder (where you have downloaded the project) write the below code and hit enter

```flask run```

2) And then open web browser and go to -> http://127.0.0.1:5000


### For Windows

1) Download this source code and double click on file -> app.py .

2) And then open web browser and go to -> http://127.0.0.1:5000


### UP next step

also update the frontend for the iam access for the account
for each user create a iam user with random password for the account with only view access to the account that they can view the doc backup on cloud

---

````
