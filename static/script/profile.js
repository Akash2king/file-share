function showSelectedFiles() {
	const fileInput = document.getElementById('fileInput');
	const fileList = document.getElementById('fileList');
	
	if (fileInput.files.length > 0) {
		fileList.style.display = 'block';
		fileList.innerHTML = '<h4 style="margin-bottom: 0.5rem; color: #333;"><i class="fas fa-file-alt"></i> Selected Files:</h4>';
		
		for (let i = 0; i < fileInput.files.length; i++) {
			const file = fileInput.files[i];
			const fileSize = (file.size / 1024 / 1024).toFixed(2);
			
			const fileItem = document.createElement('div');
			fileItem.className = 'file-list-item';
			fileItem.innerHTML = `
				<span class="file-list-name"><i class="fas fa-file"></i> ${file.name}</span>
				<span class="file-list-size">${fileSize} MB</span>
			`;
			fileList.appendChild(fileItem);
		}
	} else {
		fileList.style.display = 'none';
	}
}

function uploadWithProgress() {
	const fileInput = document.getElementById('fileInput');
	const uploadBtn = document.getElementById('uploadBtn');
	const uploadBtnText = document.getElementById('uploadBtnText');
	const progressContainer = document.getElementById('uploadProgressContainer');
	const progressFill = document.getElementById('uploadProgressFill');
	const uploadStatus = document.getElementById('uploadStatus');
	const uploadSuccess = document.getElementById('uploadSuccess');
	const uploadError = document.getElementById('uploadError');
	
	if (fileInput.files.length === 0) {
		uploadError.style.display = 'flex';
		document.getElementById('uploadErrorText').textContent = 'Please select file(s) to upload';
		setTimeout(() => {
			uploadError.style.display = 'none';
		}, 3000);
		return;
	}
	
	// Hide previous messages
	uploadSuccess.style.display = 'none';
	uploadError.style.display = 'none';
	
	// Disable upload button
	uploadBtn.disabled = true;
	uploadBtnText.innerHTML = '<span class="spinner"></span> Uploading...';
	
	// Show progress bar
	progressContainer.style.display = 'block';
	progressFill.style.width = '0%';
	progressFill.textContent = '0%';
	uploadStatus.textContent = 'Encrypting and uploading files...';
	
	// Create FormData
	const formData = new FormData(document.getElementById('uploadForm'));
	
	// Create XMLHttpRequest for progress tracking
	const xhr = new XMLHttpRequest();
	
	// Track upload progress
	xhr.upload.addEventListener('progress', function(e) {
		if (e.lengthComputable) {
			const percentComplete = Math.round((e.loaded / e.total) * 100);
			progressFill.style.width = percentComplete + '%';
			progressFill.textContent = percentComplete + '%';
			
			if (percentComplete < 100) {
				uploadStatus.textContent = `Uploading... ${percentComplete}%`;
			} else {
				uploadStatus.textContent = 'Processing and saving to S3...';
			}
		}
	});
	
	// Handle completion
	xhr.addEventListener('load', function() {
		if (xhr.status === 200) {
			progressFill.style.width = '100%';
			progressFill.textContent = '100%';
			uploadStatus.textContent = 'Upload complete!';
			
			// Show success message
			setTimeout(() => {
				uploadSuccess.style.display = 'flex';
				
				// Redirect after 2 seconds
				setTimeout(() => {
					window.location.reload();
				}, 2000);
			}, 500);
		} else {
			// Show error
			uploadError.style.display = 'flex';
			document.getElementById('uploadErrorText').textContent = 'Upload failed. Please try again.';
			
			// Reset UI
			setTimeout(() => {
				progressContainer.style.display = 'none';
				uploadBtn.disabled = false;
				uploadBtnText.innerHTML = 'Upload Files';
			}, 3000);
		}
	});
	
	// Handle errors
	xhr.addEventListener('error', function() {
		uploadError.style.display = 'flex';
		document.getElementById('uploadErrorText').textContent = 'Network error. Please check your connection.';
		
		// Reset UI
		setTimeout(() => {
			progressContainer.style.display = 'none';
			uploadBtn.disabled = false;
			uploadBtnText.innerHTML = 'Upload Files';
		}, 3000);
	});
	
	// Send request
	const form = document.getElementById('uploadForm');
	xhr.open('POST', form.action, true);
	xhr.send(formData);
}

// Keep the old function for backward compatibility
function frm_s() {
	uploadWithProgress();
}