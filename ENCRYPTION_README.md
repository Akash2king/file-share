# Flask Secure Cloud File Sharing - AES-256 Encryption

## 🔒 Security Features

This Secure Cloud File Sharing application now includes **AES-256-GCM encryption** for all uploaded files, providing military-grade security for your data.

## Features

### 1. **Automatic File Encryption**

- All uploaded files are automatically encrypted with AES-256-GCM
- Files are encrypted before being stored on disk
- Each user has a unique encryption key derived from their username
- Encryption happens transparently - no user action required

### 2. **Secure Decryption**

- Files are decrypted on-the-fly when:
  - Previewing files
  - Downloading files
  - Sharing files with other users
- Decrypted data is never stored on disk
- Only authorized users can decrypt files

### 3. **Visual Security Indicators**

- 🔒 Blue "Encrypted" badge on all file cards
- Security notice in upload section
- Clear indication that files are protected

## Installation

1. Install required dependencies:

```bash
pip install -r requirements.txt
```

2. Run the application:

```bash
python app.py
```

3. **(Optional)** Migrate existing files:

```bash
python migrate_encryption.py
```

## How It Works

### Encryption Process

1. User uploads a file
2. File data is read into memory
3. AES-256-GCM encryption is applied using user-specific key
4. Encrypted data is saved with `.enc` extension
5. Original file data is discarded

### Decryption Process

1. User requests file (preview/download)
2. Encrypted file is read from disk
3. File is decrypted using the owner's encryption key
4. Decrypted data is sent to user
5. No decrypted data is stored on disk

### Key Derivation

- Uses PBKDF2 with SHA-256
- 100,000 iterations for key strength
- Unique key per user based on username
- Master password provides additional security layer

## Security Specifications

- **Algorithm**: AES-256-GCM (Advanced Encryption Standard)
- **Mode**: Galois/Counter Mode (provides both encryption and authentication)
- **Key Size**: 256 bits
- **IV Size**: 128 bits (randomly generated per file)
- **Authentication Tag**: 128 bits
- **Key Derivation**: PBKDF2-HMAC-SHA256 with 100,000 iterations

## File Storage Format

Encrypted files are stored with the following structure:

```
[16 bytes IV][16 bytes Authentication Tag][Encrypted Data]
```

## Configuration

You can customize the encryption settings in `app.py`:

```python
ENCRYPTION_MASTER_PASSWORD = 'YourSecurePasswordHere'
```

**Important**: Change the master password in production!

## Migrating Existing Files

If you have existing unencrypted files, run the migration script:

```bash
python migrate_encryption.py
```

This will:

- Find all unencrypted files
- Encrypt them with AES-256
- Replace originals with encrypted versions
- Maintain file sharing permissions

**Warning**: This is a one-way operation. Back up your files first!

## Security Best Practices

1. **Change Default Keys**: Update `ENCRYPTION_MASTER_PASSWORD` in production
2. **Secure Storage**: Keep master password in environment variables
3. **Regular Backups**: Maintain encrypted backups of important data
4. **HTTPS**: Always use HTTPS in production to protect data in transit
5. **Access Control**: Use strong passwords for user accounts

## Sharing Encrypted Files

When you share a file:

- The file remains encrypted on disk
- Only authorized users (owner + shared users) can decrypt it
- Decryption uses the **owner's key** (not the viewer's key)
- This ensures file integrity across sharing

## Performance Considerations

- Encryption/decryption happens in memory
- Minimal performance impact for small to medium files (<100MB)
- Large files (>500MB) may experience slight delays
- No persistent performance impact on storage

## Troubleshooting

### Files won't decrypt

- Ensure the encryption master password hasn't changed
- Check that user still exists in the system
- Verify file has `.enc` extension

### Migration fails

- Ensure all files are accessible
- Check disk space for encrypted copies
- Run with appropriate permissions

## Technical Details

### Dependencies

- `cryptography`: Python cryptography library
- `Flask`: Web framework
- Standard library modules for file operations

### Compatibility

- Works with all file types
- No size limitations (within disk space)
- Compatible with file preview system
- Works with sharing and permissions

## Future Enhancements

- [ ] End-to-end encryption for sharing
- [ ] Key rotation mechanism
- [ ] Encrypted file versioning
- [ ] Audit logging for encryption/decryption events
- [ ] Multi-factor authentication integration

## License

This encryption implementation is part of the Flask Secure Cloud File Sharing project.

## Support

For security-related issues or questions, please review the code or contact the development team.

---

**Remember**: Security is a process, not a product. Always keep your software updated and follow security best practices!
