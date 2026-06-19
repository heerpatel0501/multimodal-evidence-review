// Initialize Icons
lucide.createIcons();

// File Upload Preview
const fileInput = document.getElementById('images');
const dropZone = document.getElementById('dropZone');
const previewContainer = document.getElementById('imagePreview');

fileInput.addEventListener('change', handleFiles);

// Drag and drop styles
['dragenter', 'dragover'].forEach(evt => {
    dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
});

['dragleave', 'drop'].forEach(evt => {
    dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
    });
});

function handleFiles() {
    previewContainer.innerHTML = '';
    const files = Array.from(fileInput.files);
    
    // Update text
    const textEl = dropZone.querySelector('.upload-text strong');
    if (files.length > 0) {
        textEl.textContent = `${files.length} file(s) selected`;
    } else {
        textEl.textContent = `Click or drag photos here`;
    }

    files.forEach(file => {
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = function(e) {
                const img = document.createElement('img');
                img.src = e.target.result;
                img.className = 'preview-img';
                previewContainer.appendChild(img);
            }
            reader.readAsDataURL(file);
        }
    });
}

// Form Submission
document.getElementById('claimForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const submitBtn = document.getElementById('submitBtn');
    const btnIcon = submitBtn.querySelector('.btn-icon');
    const btnText = submitBtn.querySelector('span');
    const loader = document.getElementById('btnLoader');
    const resultsContent = document.getElementById('resultsContent');
    
    // UI Loading state
    submitBtn.disabled = true;
    btnIcon.classList.add('hidden');
    loader.classList.remove('hidden');
    btnText.textContent = 'Processing...';
    
    // Show skeleton layout
    resultsContent.className = '';
    resultsContent.innerHTML = `
        <div class="skeleton-pulse" style="display:flex; flex-direction:column; gap:1rem; height:100%;">
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:1rem;">
                <div style="height:100px; background:rgba(255,255,255,0.05); border-radius:16px;"></div>
                <div style="height:100px; background:rgba(255,255,255,0.05); border-radius:16px;"></div>
                <div style="height:100px; background:rgba(255,255,255,0.05); border-radius:16px;"></div>
            </div>
            <div style="height:150px; background:rgba(255,255,255,0.05); border-radius:16px;"></div>
            <div style="height:100px; background:rgba(255,255,255,0.05); border-radius:16px;"></div>
        </div>
    `;
    
    const formData = new FormData(this);
    
    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            body: formData
        });
        
        let data;
        try {
            data = await response.json();
        } catch (e) {
            // Handle the case where GitHub Pages returns a 404 HTML page instead of JSON
            if (window.location.hostname.includes('github.io')) {
                throw new Error("This is a GitHub Pages static preview! The AI backend cannot run here. Please run 'python code/app.py' locally to actually process claims.");
            }
            throw new Error("API returned an invalid response. Is the Python backend running?");
        }
        
        if (!response.ok) {
            throw new Error(data.error || 'Server error occurred');
        }
        
        // Parse results
        const statusClass = 
            data.claim_status === 'supported' ? 'status-supported' :
            data.claim_status === 'contradicted' ? 'status-contradicted' : 'status-warning';
            
        const statusIcon = 
            data.claim_status === 'supported' ? 'check-circle' :
            data.claim_status === 'contradicted' ? 'x-circle' : 'alert-circle';
            
        // Render beautiful results
        resultsContent.innerHTML = `
            <div class="dashboard-metrics" style="animation: fadeInUp 0.5s ease-out;">
                
                <div class="metric-card">
                    <div class="metric-label"><i data-lucide="shield"></i> Status</div>
                    <div class="metric-value">
                        <span class="status-badge ${statusClass}">
                            <i data-lucide="${statusIcon}" style="width:16px; height:16px;"></i>
                            ${data.claim_status.replace(/_/g, ' ')}
                        </span>
                    </div>
                </div>

                <div class="metric-card">
                    <div class="metric-label"><i data-lucide="alert-triangle"></i> Severity</div>
                    <div class="metric-value" style="color: ${data.severity === 'high' ? 'var(--status-error)' : 'var(--status-info)'}">
                        ${data.severity}
                    </div>
                </div>

                <div class="metric-card">
                    <div class="metric-label"><i data-lucide="tag"></i> Object Part</div>
                    <div class="metric-value">${data.object_part}</div>
                </div>
            </div>

            <div class="detail-block" style="animation: fadeInUp 0.5s ease-out 0.1s both;">
                <div class="detail-title"><i data-lucide="file-search"></i> Justification</div>
                <div class="detail-text">${data.claim_status_justification}</div>
            </div>
            
            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:1rem; animation: fadeInUp 0.5s ease-out 0.2s both;">
                <div class="detail-block" style="margin:0;">
                    <div class="detail-title"><i data-lucide="check-square"></i> Evidence Standard</div>
                    <div class="detail-text" style="font-weight:600; color: ${data.evidence_standard_met ? 'var(--status-success)' : 'var(--status-error)'}; margin-bottom: 5px;">
                        ${data.evidence_standard_met ? 'Standard Met' : 'Standard NOT Met'}
                    </div>
                    <div class="detail-text" style="font-size:0.9rem; color:var(--text-muted);">${data.evidence_standard_met_reason}</div>
                </div>
                
                <div class="detail-block" style="margin:0;">
                    <div class="detail-title"><i data-lucide="flag"></i> Risk & Issue</div>
                    <div class="detail-text" style="font-size:0.9rem; margin-bottom:8px;">
                        <strong>Risk Flags:</strong> <span style="text-transform:capitalize;">${data.risk_flags.replace(/_/g, ' ')}</span>
                    </div>
                    <div class="detail-text" style="font-size:0.9rem;">
                        <strong>Issue Type:</strong> <span style="text-transform:capitalize;">${data.issue_type}</span>
                    </div>
                </div>
            </div>
        `;
        
        lucide.createIcons(); // re-initialize icons in new HTML
        
    } catch (error) {
        resultsContent.innerHTML = `
            <div class="detail-block" style="border-color: var(--status-error); background: rgba(239, 68, 68, 0.1);">
                <div class="detail-title" style="color: var(--status-error);"><i data-lucide="alert-octagon"></i> System Error</div>
                <div class="detail-text">${error.message}</div>
            </div>
        `;
        lucide.createIcons();
    } finally {
        submitBtn.disabled = false;
        btnIcon.classList.remove('hidden');
        loader.classList.add('hidden');
        btnText.textContent = 'Run AI Analysis';
    }
});
