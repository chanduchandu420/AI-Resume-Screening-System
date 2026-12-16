function resolveApiUrl() {
    const raw = (
        import.meta.env.VITE_API_BASE_URL ||
        import.meta.env.VITE_API_URL ||
        (import.meta.env.DEV ? 'http://127.0.0.1:8000/api' : '/api')
    ).trim().replace(/\/+$/, '');

    return raw.endsWith('/api') ? raw : `${raw}/api`;
}

const API_URL = resolveApiUrl();

export const saveJobDescription = async (jobDescription) => {
    const formData = new FormData();
    formData.append('job_description', jobDescription);
    const response = await fetch(`${API_URL}/jobs`, {
        method: 'POST',
        body: formData,
    });
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errorData.detail || 'Failed to save Job Description');
    }
    return response.json();
};

export const uploadResumes = async (jobId, files) => {
    const formData = new FormData();
    formData.append('job_id', jobId);
    files.forEach(file => {
        formData.append('files', file);
    });
    
    const response = await fetch(`${API_URL}/screen`, {
        method: 'POST',
        body: formData,
    });
    
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errorData.detail || `Upload failed with status ${response.status}`);
    }
    
    return response.json();
};

export const getDashboardStats = async () => {
    const response = await fetch(`${API_URL}/dashboard`);
    if (!response.ok) {
        throw new Error('Failed to fetch dashboard statistics');
    }
    return response.json();
};

export const getCandidates = async () => {
    const response = await fetch(`${API_URL}/candidates`);
    if (!response.ok) {
        throw new Error('Failed to fetch candidates list');
    }
    return response.json();
};

export const getCandidateDetails = async (id) => {
    const response = await fetch(`${API_URL}/candidates/${id}`);
    if (!response.ok) {
        throw new Error(`Failed to fetch details for candidate ${id}`);
    }
    return response.json();
};

export const clearResults = async () => {
    const response = await fetch(`${API_URL}/results`, {
        method: 'DELETE',
    });
    if (!response.ok) {
        throw new Error('Failed to clear application data');
    }
    return response.json();
};
