from flask import *
from flask import render_template, send_file, session, redirect, url_for

import shutil, os, datetime, random
import mimetypes
import json
import io
import boto3
from botocore.exceptions import NoCredentialsError
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import IAM and credential management
from iam_manager import (
    create_iam_user_for_app_user,
    delete_iam_user_for_app_user,
    delete_user_s3_files,
    ensure_s3_bucket_exists,
    get_user_s3_client,
    s3_client as s3_admin_client, # Admin client for backend operations
    S3_BUCKET_NAME,
    AWS_REGION
)
from credential_manager import (
    save_user_credentials,
    load_user_credentials,
    delete_user_credentials
)
#########################
# AWS S3 Configuration  #
#########################
# Per-user IAM credentials are managed by iam_manager.py
# Ensure S3 bucket exists on startup
ensure_s3_bucket_exists()

def upload_to_s3_with_user_creds(username, file_bytes, s3_key, content_type='application/octet-stream'):
	"""Upload to S3 using admin client with ABAC tags for isolation"""
	try:
		# Use admin client to perform the upload since user IAM is read-only
		# Add Owner tag for ABAC (Attribute-Based Access Control)
		iam_username = f"app-user-{username}"
		s3_admin_client.upload_fileobj(
			io.BytesIO(file_bytes),
			S3_BUCKET_NAME,
			s3_key,
			ExtraArgs={
				'ContentType': content_type,
				'Tagging': f'Owner={iam_username}&ManagedBy=SecureFileShareApp&AppUser={username}'
			}
		)
		print(f"Uploaded {s3_key} with Owner tag: {iam_username}")
		return True
	except NoCredentialsError:
		print('AWS credentials not available.')
		return False
	except Exception as e:
		print(f'S3 upload error: {e}')
		return False

def download_from_s3_with_user_creds(username, s3_key):
	"""Download encrypted file from S3 using admin client"""
	try:
		file_obj = io.BytesIO()
		s3_admin_client.download_fileobj(S3_BUCKET_NAME, s3_key, file_obj)
		file_obj.seek(0)
		return file_obj.read()
	except Exception as e:
		print(f'S3 download error: {e}')
		return None

def delete_from_s3_with_user_creds(username, s3_key):
	"""Delete file from S3 using admin client"""
	try:
		s3_admin_client.delete_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
		return True
	except Exception as e:
		print(f'S3 delete error: {e}')
		return False

app = Flask(__name__, static_folder="static", template_folder="template")
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'BoATz1B_-8s0Qth5vwvsummr_qYXzRrSmMGr6TsDkvo')

# Encryption settings - Loaded from environment variables
ENCRYPTION_MASTER_PASSWORD = os.getenv('ENCRYPTION_MASTER_PASSWORD', 'CloudDriveSecureMasterKey2025')

def get_encryption_key(username):
	"""Generate a unique encryption key for each user based on their username"""
	salt = b'CloudDriveSalt2025'  # In production, use unique salt per user
	kdf = PBKDF2HMAC(
		algorithm=hashes.SHA256(),
		length=32,
		salt=salt + username.encode(),
		iterations=100000,
		backend=default_backend()
	)
	return kdf.derive(ENCRYPTION_MASTER_PASSWORD.encode())

def encrypt_file(file_data, username):
	"""Encrypt file data using AES-256-GCM"""
	try:
		key = get_encryption_key(username)
		iv = os.urandom(16)  # Generate random IV
		
		cipher = Cipher(
			algorithms.AES(key),
			modes.GCM(iv),
			backend=default_backend()
		)
		encryptor = cipher.encryptor()
		
		encrypted_data = encryptor.update(file_data) + encryptor.finalize()
		
		# Return IV + Tag + Encrypted Data
		return iv + encryptor.tag + encrypted_data
	except Exception as e:
		print(f"Encryption error: {e}")
		return None

def decrypt_file(encrypted_data, username):
	"""Decrypt file data using AES-256-GCM"""
	try:
		key = get_encryption_key(username)
		
		# Extract IV (16 bytes), Tag (16 bytes), and encrypted data
		iv = encrypted_data[:16]
		tag = encrypted_data[16:32]
		encrypted_content = encrypted_data[32:]
		
		cipher = Cipher(
			algorithms.AES(key),
			modes.GCM(iv, tag),
			backend=default_backend()
		)
		decryptor = cipher.decryptor()
		
		decrypted_data = decryptor.update(encrypted_content) + decryptor.finalize()
		return decrypted_data
	except Exception as e:
		print(f"Decryption error: {e}")
		return None

def rf(a):
	return open(a,"r").read()

def get_shares_file(username):
	shares_file = f"profiles/{username}/shares.json"
	if not os.path.exists(shares_file):
		with open(shares_file, 'w') as f:
			json.dump({"outgoing": {}, "incoming": {}}, f)
	return shares_file

def load_shares(username):
	shares_file = get_shares_file(username)
	with open(shares_file, 'r') as f:
		return json.load(f)

def save_shares(username, shares_data):
	shares_file = get_shares_file(username)
	with open(shares_file, 'w') as f:
		json.dump(shares_data, f, indent=2)

def get_user_files_with_sharing(username):
	files = []
	space = 0
	shares = load_shares(username)
	
	files_dir = f"profiles/{username}/files"
	if not os.path.exists(files_dir):
		return files, 0
		
	for i in os.listdir(files_dir):
		if i.endswith('.enc'):  # Encrypted files
			original_name = i[:-4]  # Remove .enc extension
			file_size = os.path.getsize(f"{files_dir}/{i}")
			shared_with = list(shares["outgoing"].get(original_name, {}).keys())
			files.append({
				"name": original_name,
				"size": str(round(file_size/1024/1024)) + " mb",
				"owner": username,
				"is_owner": True,
				"permission": "owner",
				"shared_with": shared_with,
				"shared_count": len(shared_with)
			})
			space += file_size/1024/1024
	
	return files, round(space)

def get_shared_files(username):
	shared_files = []
	shares = load_shares(username)
	
	for owner, files_shared in shares["incoming"].items():
		for filename, permission in files_shared.items():
			file_path = f"profiles/{owner}/files/{filename}.enc"
			if os.path.exists(file_path):
				file_size = os.path.getsize(file_path)
				shared_files.append({
					"name": filename,
					"size": str(round(file_size/1024/1024)) + " mb",
					"owner": owner,
					"is_owner": False,
					"permission": permission,
					"shared_with": [],
					"shared_count": 0
				})
	
	return shared_files

def check_file_access(username, owner, filename, required_permission='view'):
	if username == owner:
		return True
	
	shares = load_shares(username)
	permission = shares["incoming"].get(owner, {}).get(filename)
	
	if not permission:
		return False
	
	if required_permission == 'view':
		return permission in ['view', 'edit', 'owner']
	elif required_permission == 'edit':
		return permission in ['edit', 'owner']
	elif required_permission == 'owner':
		return permission == 'owner'
	
	return False

def _preview_unlock_token(owner, filename):
	return f"{owner}::{filename}"

def _session_has_preview_unlock(session, owner, filename):
	tok = _preview_unlock_token(owner, filename)
	unlocked = session.get('unlocked_previews') or []
	return tok in unlocked

def _session_add_preview_unlock(session, owner, filename):
	unlocked = list(session.get('unlocked_previews') or [])
	tok = _preview_unlock_token(owner, filename)
	if tok not in unlocked:
		unlocked.append(tok)
	session['unlocked_previews'] = unlocked
	session.modified = True

def preview_unlock_key(owner, filename):
	return f"{owner}||{filename}"

def is_preview_unlocked(session_obj, owner, filename):
	key = preview_unlock_key(owner, filename)
	return key in session_obj.get('unlocked_previews', [])

def can_preview_file(current_user, owner, filename):
	if not current_user:
		return False
	if owner == current_user:
		return True
	return check_file_access(current_user, owner, filename, 'view')

@app.route("/",methods=["GET"])
def main():
	return render_template("index.html")

@app.route("/dashboard", methods=["GET"])
def dashboard():
	if 'username' not in session:
		return redirect(url_for('main3'))
	
	username = session['username']
	password = session['password']
	name = session['name']
	
	files, space = get_user_files_with_sharing(username)
	shared_files = get_shared_files(username)
	all_users = [u for u in os.listdir("profiles") if os.path.isdir(f"profiles/{u}") and u != "username" and u != username]
	
	return render_template("dashboard.html", 
		name=name, 
		files=files, 
		password=password, 
		username=username, 
		space=space, 
		nf=len(files), 
		shared_files=shared_files, 
		all_users=all_users,
		bucket_name=S3_BUCKET_NAME,
		aws_region=AWS_REGION
	)

@app.route("/sign_up", methods=["GET","POST"])
def main2():
	if (request.method == "GET"):
		return render_template("signup.html", message="")
	else:
		w = [request.form["username"], request.form["password"], request.form["email"], request.form["name"]]
		if (w[0] in os.listdir("profiles")):
			return render_template("signup.html", message="Account already exists")
		else:
			# Create IAM user for S3 access
			print(f"Creating IAM user for {w[0]}...")
			iam_creds = create_iam_user_for_app_user(w[0])
			
			if not iam_creds:
				return render_template("signup.html", message="Error creating AWS credentials. Please try again.")
			
			# Create local profile
			os.mkdir("profiles/"+w[0])
			open("profiles/"+w[0]+"/password","w").write(w[1])
			open("profiles/"+w[0]+"/email","w").write(w[2])
			open("profiles/"+w[0]+"/name","w").write(w[3])
			os.mkdir("profiles/"+w[0]+"/files")
			get_shares_file(w[0])  # Create shares.json
			
			# Save encrypted AWS credentials including console password
			save_user_credentials(
				w[0], 
				iam_creds['access_key_id'], 
				iam_creds['secret_access_key'],
				iam_creds.get('console_password')
			)
			print(f"IAM user created and credentials saved for {w[0]}")
			
			session.permanent = True
			session['username'] = w[0]
			session['password'] = w[1]
			session['name'] = w[3]
			return redirect(url_for('dashboard'))

@app.route("/sign_in", methods=["GET","POST"])
def main3():
	if (request.method == "GET"):
		if 'username' in session:
			return redirect(url_for('dashboard'))
		return render_template("signin.html", message="")
	else:
		w = [request.form["username"], request.form["password"]]
		if (w[0] in os.listdir("profiles")):
			if (w[1] == rf("profiles/"+w[0]+"/password")):
				session.permanent = True
				session['username'] = w[0]
				session['password'] = w[1]
				session['name'] = rf("profiles/"+w[0]+"/name")
				return redirect(url_for('dashboard'))
			else:
				return render_template("signin.html",message="Wrong password")
		else:
			return render_template("signin.html", message="No such accounts")

@app.route("/upload/<user>/<pas>/file", methods=["POST"])
def main4(user, pas):
	if (request.method == "POST"):
		w = [user,pas]
		if (w[0] in os.listdir("profiles")):
			if (w[1] == rf("profiles/"+w[0]+"/password")):
				fles = request.files.getlist("files[]")
				for file in fles:
					# Read file data
					file_data = file.read()
					# Encrypt file data
					encrypted_data = encrypt_file(file_data, w[0])
					if encrypted_data:
						# Save encrypted file with .enc extension
						encrypted_path = f"profiles/{w[0]}/files/{file.filename}.enc"
						with open(encrypted_path, 'wb') as f:
							f.write(encrypted_data)
						# Upload encrypted file to AWS S3
						s3_key = f"{w[0]}/files/{file.filename}.enc"
						upload_success = upload_to_s3_with_user_creds(w[0], encrypted_data, s3_key)
						if not upload_success:
							print(f"Failed to upload {s3_key} to S3.")
				return jsonify({"success": True, "message": "Files uploaded successfully"})
			else:
				return jsonify({"success": False, "message": "Invalid password"}), 401
		else:
			return jsonify({"success": False, "message": "User not found"}), 404

@app.route("/delete/<user>/<pas>/name/<name>", methods=["GET"])
def main5(user, pas, name):
	if (request.method == "GET"):
		w = [user,pas]
		if (w[0] in os.listdir("profiles")):
			if (w[1] == rf("profiles/"+w[0]+"/password")):
				# Delete from S3
				s3_key = f"{w[0]}/files/{name}.enc"
				delete_from_s3_with_user_creds(w[0], s3_key)
				
				# Delete local file if exists
				encrypted_file = f"profiles/{w[0]}/files/{name}.enc"
				if os.path.exists(encrypted_file):
					os.remove(encrypted_file)
					
				# Remove sharing entries
				shares = load_shares(w[0])
				if name in shares["outgoing"]:
					del shares["outgoing"][name]
					save_shares(w[0], shares)
					
				return redirect(url_for('dashboard'))
			else:
				return redirect(url_for('main3'))
		else:
			return redirect(url_for('main3'))

@app.route("/download/<user>/<pas>/name/<name>", methods=["GET"])
def main15(user, pas, name):
	if (request.method == "GET"):
		w = [user,pas]
		if (w[0] in os.listdir("profiles")):
			if (w[1] == rf("profiles/"+w[0]+"/password")):
				# Try to download from S3 first, fallback to local file
				s3_key = f"{w[0]}/files/{name}.enc"
				encrypted_data = download_from_s3_with_user_creds(w[0], s3_key)
				
				# Fallback to local file if S3 download fails
				if not encrypted_data:
					encrypted_file = f"profiles/{w[0]}/files/{name}.enc"
					if os.path.exists(encrypted_file):
						with open(encrypted_file, 'rb') as f:
							encrypted_data = f.read()
				
				if encrypted_data:
					# Decrypt file
					decrypted_data = decrypt_file(encrypted_data, w[0])
					if decrypted_data:
						# Send decrypted file
						return send_file(
							io.BytesIO(decrypted_data),
							as_attachment=True,
							download_name=name,
							mimetype='application/octet-stream'
						)
			else:
				return ""
		else:
			return ""

@app.route("/logout", methods=["GET"])
def logout():
	session.clear()
	return redirect(url_for('main'))

@app.route("/delete_account", methods=["POST"])
def delete_account():
	"""Delete user account, IAM user, S3 files, and local data"""
	username = session.get('username')
	password = request.form.get('password')
	
	if not username or password != rf(f"profiles/{username}/password"):
		return jsonify({"success": False, "message": "Unauthorized"}), 403
	
	try:
		# Delete IAM user and policies
		delete_iam_user_for_app_user(username)
		
		# Delete S3 files
		delete_user_s3_files(username)
		
		# Delete local credentials
		delete_user_credentials(username)
		
		# Delete local profile directory
		import shutil
		shutil.rmtree(f"profiles/{username}")
		
		# Clear session
		session.clear()
		
		return jsonify({"success": True, "message": "Account deleted successfully"})
	except Exception as e:
		print(f"Error deleting account: {e}")
		return jsonify({"success": False, "message": str(e)}), 500

@app.route("/share", methods=["POST"])
def share_file():
	data = request.json
	owner = data.get('owner')
	password = data.get('password')
	filename = data.get('filename')
	share_with = data.get('share_with')
	permission = data.get('permission', 'view')
	
	if owner not in os.listdir("profiles") or password != rf(f"profiles/{owner}/password"):
		return jsonify({"success": False, "message": "Unauthorized"}), 403
	
	if share_with not in os.listdir("profiles"):
		return jsonify({"success": False, "message": "User not found"}), 404
	
	# Update owner's outgoing shares
	owner_shares = load_shares(owner)
	if filename not in owner_shares["outgoing"]:
		owner_shares["outgoing"][filename] = {}
	owner_shares["outgoing"][filename][share_with] = permission
	save_shares(owner, owner_shares)
	
	# Update recipient's incoming shares
	recipient_shares = load_shares(share_with)
	if owner not in recipient_shares["incoming"]:
		recipient_shares["incoming"][owner] = {}
	recipient_shares["incoming"][owner][filename] = permission
	save_shares(share_with, recipient_shares)
	
	return jsonify({"success": True, "message": f"File shared with {share_with}"})

@app.route("/unshare", methods=["POST"])
def unshare_file():
	data = request.json
	owner = data.get('owner')
	password = data.get('password')
	filename = data.get('filename')
	unshare_with = data.get('unshare_with')
	
	if owner not in os.listdir("profiles") or password != rf(f"profiles/{owner}/password"):
		return jsonify({"success": False, "message": "Unauthorized"}), 403
	
	# Remove from owner's outgoing shares
	owner_shares = load_shares(owner)
	if filename in owner_shares["outgoing"] and unshare_with in owner_shares["outgoing"][filename]:
		del owner_shares["outgoing"][filename][unshare_with]
		if not owner_shares["outgoing"][filename]:
			del owner_shares["outgoing"][filename]
		save_shares(owner, owner_shares)
	
	# Remove from recipient's incoming shares
	if unshare_with in os.listdir("profiles"):
		recipient_shares = load_shares(unshare_with)
		if owner in recipient_shares["incoming"] and filename in recipient_shares["incoming"][owner]:
			del recipient_shares["incoming"][owner][filename]
			if not recipient_shares["incoming"][owner]:
				del recipient_shares["incoming"][owner]
			save_shares(unshare_with, recipient_shares)
	
	return jsonify({"success": True, "message": "File unshared"})

def _serve_decrypted_preview(owner, name):
	"""Load ciphertext for owner/name, decrypt, return Flask response or None."""
	current_user = session.get('username')
	if not current_user:
		return None
	if owner != current_user and not check_file_access(current_user, owner, name, 'view'):
		return None
	if not _session_has_preview_unlock(session, owner, name):
		return None

	s3_key = f"{owner}/files/{name}.enc"
	encrypted_data = download_from_s3_with_user_creds(owner, s3_key)
	if not encrypted_data:
		encrypted_file = f"profiles/{owner}/files/{name}.enc"
		if os.path.exists(encrypted_file):
			with open(encrypted_file, 'rb') as f:
				encrypted_data = f.read()

	if not encrypted_data:
		return None
	decrypted_data = decrypt_file(encrypted_data, owner)
	if not decrypted_data:
		return None
	mime_type, _ = mimetypes.guess_type(name)
	if mime_type and (mime_type.startswith('image/') or
					  mime_type.startswith('text/') or
					  mime_type == 'application/pdf' or
					  mime_type.startswith('video/') or
					  mime_type.startswith('audio/')):
		return send_file(io.BytesIO(decrypted_data), mimetype=mime_type)
	return Response("File preview not available for this type", status=400)

@app.route("/api/unlock_preview", methods=["POST"])
def unlock_preview():
	"""Confirm identity with account password, then allow decrypted preview for one file (session-scoped)."""
	if 'username' not in session:
		return jsonify({"success": False, "message": "Not signed in"}), 401
	data = request.get_json(silent=True) or {}
	owner = data.get('owner')
	filename = data.get('filename')
	password = data.get('password')
	username = session['username']
	if not owner or not filename or password is None:
		return jsonify({"success": False, "message": "Missing owner, filename, or password"}), 400
	if password != rf(f"profiles/{username}/password"):
		return jsonify({"success": False, "message": "Incorrect password"}), 403
	if owner != username and not check_file_access(username, owner, filename, 'view'):
		return jsonify({"success": False, "message": "Access denied"}), 403
	_session_add_preview_unlock(session, owner, filename)
	return jsonify({"success": True, "message": "Preview unlocked for this session"})

@app.route("/preview_secure/<owner>/name/<name>", methods=["GET"])
def preview_secure(owner, name):
	"""Decrypted preview only after POST /api/unlock_preview for this file."""
	resp = _serve_decrypted_preview(owner, name)
	if resp is None:
		return "", 403
	return resp

@app.route("/preview/<owner>/<pas>/name/<name>", methods=["GET"])
def preview_file(owner, pas, name):
	"""Deprecated: plaintext preview without unlock is disabled; use unlock + /preview_secure."""
	return "", 403

@app.route("/download_shared/<owner>/name/<name>", methods=["GET"])
def download_shared(owner, name):
	current_user = session.get('username')
	if not current_user:
		return "", 403
	
	if not check_file_access(current_user, owner, name, 'view'):
		return "", 403
	if not _session_has_preview_unlock(session, owner, name):
		return "", 403

	# Try to download from S3 first, fallback to local file
	s3_key = f"{owner}/files/{name}.enc"
	encrypted_data = download_from_s3_with_user_creds(owner, s3_key)

	if not encrypted_data:
		encrypted_file = f"profiles/{owner}/files/{name}.enc"
		if os.path.exists(encrypted_file):
			with open(encrypted_file, 'rb') as f:
				encrypted_data = f.read()

	if encrypted_data:
		decrypted_data = decrypt_file(encrypted_data, owner)
		if decrypted_data:
			return send_file(
				io.BytesIO(decrypted_data),
				as_attachment=True,
				download_name=name,
				mimetype='application/octet-stream'
			)
	return "", 403

@app.route('/api/get-aws-credentials')
def get_aws_credentials():
	"""API endpoint to retrieve user's AWS Console login credentials"""
	try:
		if 'username' not in session:
			return jsonify({'success': False, 'error': 'Not authenticated'})
		
		username = session['username']
		
		# Load user's encrypted credentials
		creds = load_user_credentials(username)
		
		if not creds:
			return jsonify({
				'success': False,
				'error': 'No AWS credentials found. Please contact administrator.'
			})
		
		# Get AWS account ID for signin URL
		try:
			sts_client = boto3.client('sts', 
				aws_access_key_id=creds['access_key_id'],
				aws_secret_access_key=creds['secret_access_key'],
				region_name=creds.get('region', 'us-east-1')
			)
			account_id = sts_client.get_caller_identity()['Account']
		except Exception as e:
			print(f"Error getting account ID: {e}")
			account_id = "YOUR-ACCOUNT-ID"
		
		console_url = f"https://{account_id}.signin.aws.amazon.com/console"
		
		return jsonify({
			'success': True,
			'iam_username': f"app-user-{username}",
			'console_password': creds.get('console_password', 'Not available'),
			'console_url': console_url,
			'region': creds.get('region', 'us-east-1')
		})
	
	except Exception as e:
		print(f"Error fetching AWS credentials: {e}")
		return jsonify({
			'success': False,
			'error': str(e)
		})

if __name__ == '__main__':
	# We exclude 'profiles' from the reloader to prevent the app from restarting
	# every time a user uploads an encrypted file.
	app.run(debug=True, port=5000,host="0.0.0.0" ,extra_files=[])

